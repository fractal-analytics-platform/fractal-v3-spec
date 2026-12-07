from _models import (
    Dataset,
    Job,
    Plan,
    Record,
    Workflow,
)
from _protocols import DatabaseInterface, RunnerInterface, StoppingConditionHook


class JobIDIterator:
    _count: int = 0

    def __next__(self) -> int:
        self._count += 1
        return self._count


_JOB_ID = JobIDIterator()


def make_plan(
    run_id: int,
    workflow: Workflow,
    records: list[Record],
    applied_jobs: set[str],
) -> Plan:
    # The plan is a pure function. It reads the records as they are now, and it
    # holds the jobs of every step that are ready. Each job holds the id of the run.
    nodes = {record.node for record in records}
    scan_nodes = sorted(node for node in nodes if "/" not in node)
    jobs = []
    for step in workflow.steps:
        for scan_node in scan_nodes:
            # A job of the first step takes a node of the scan. A job of a later
            # step takes the node that the step before created.
            job_input = scan_node if step.ind == 0 else f"{scan_node}/step-{step.ind - 1}"
            job_hash = f"{scan_node}/step-{step.ind}"
            # A job is ready when its input exists. The engine creates no job
            # while an applied job with the same hash exists.
            if job_input in nodes and job_hash not in applied_jobs:
                jobs.append(Job(run_id=run_id, id=next(_JOB_ID), hash=job_hash))
    # In this example the workflow requires every node, and no step is temporary.
    # A real plan names the nodes that the workflow no longer requires in `deletes`,
    # and the nodes of a temporary step that no later job needs in `clears`.
    return Plan(deletes=[], clears=[], jobs=jobs)


def run(
    run_id: int,
    dataset: Dataset,
    workflow: Workflow,
    store: DatabaseInterface,
    runner: RunnerInterface,
    stopping_condition_hook: StoppingConditionHook | None = None,
):
    print()
    print(f"[engine] Start the loop of the run {run_id}.")
    # The loop holds no state of the run. Each pass reads the database, takes the
    # first rule that holds, and does one action. Then the next pass reads again.
    while True:
        if stopping_condition_hook is not None and stopping_condition_hook():
            # Stop processing, because the stopping condition is True. The loop
            # writes nothing more, and the run record stays active.
            print(f"[engine] The loop of the run {run_id} stops.")
            return

        # Read. The plan is from the records as they are now, and it reads no state
        # of the run. The job records say what the jobs of the run do now.
        plan = make_plan(
            run_id,
            workflow,
            store.get_records(dataset.id),
            store.get_applied_jobs(dataset.id),
        )
        job_records = store.get_job_records(run_id)
        started = {record.hash for record in job_records}
        running = [
            record.job_id for record in job_records if record.state in ("submitted", "running")
        ]
        waiting = store.get_waiting_job_records(dataset.id)
        # The loop starts a job with one hash only one time in a run.
        new_jobs = [job for job in plan.jobs if job.hash not in started]
        print(f"[engine] {plan=}")
        print(f"[engine] {len(running)} jobs run, {len(waiting)} job results wait.")

        # 1. Apply. A job result waits, also one that an earlier run left. Other
        #    jobs can still run.
        if waiting:
            store.write_result(dataset.id, runner.run_system_task("apply", waiting))
        # 2. Wait. The plan holds a delete or a clear, and a job still runs. The
        #    loop starts nothing from this plan.
        elif (plan.deletes or plan.clears) and running:
            runner.wait_for_ended_jobs(running, write_hook=store.write_update)
        # 3. Delete. A real loop stores the nodes in the database first, so that
        #    a later run can finish a delete that stopped.
        elif plan.deletes:
            store.write_result(dataset.id, runner.run_system_task("delete", plan.deletes))
        # 4. Clear.
        elif plan.clears:
            store.write_result(dataset.id, runner.run_system_task("clear", plan.clears))
        # 5. Jobs. The plan holds a job that the run did not start. The new jobs
        #    start next to the jobs that still run.
        elif new_jobs:
            store.add_job_records(new_jobs)
            for job in new_jobs:
                runner.submit_job(job)
        # 6. Wait. Nothing to start, and a job still runs.
        elif running:
            runner.wait_for_ended_jobs(running, write_hook=store.write_update)
        # 7. The end. Nothing to start, no job runs and no job result waits. A real
        #    loop reads the end state from the last plan: the run is complete when
        #    every step is closed. Here, a failed job is enough.
        else:
            failed = [record for record in job_records if record.state == "failed"]
            store.end_run(run_id, "incomplete" if failed else "complete")
            return
        print()
