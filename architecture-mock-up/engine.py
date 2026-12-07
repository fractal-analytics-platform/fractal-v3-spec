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
    # The loop holds no state of the run. It reads the records and the job records
    # from the database before each plan. `plan_ind` is only for the printed text.
    plan_ind = 0

    # 0. Before the first plan: the job results that an earlier run left. That run
    #    stopped after its jobs ended and before their apply. A real loop also
    #    finishes a delete or a clear that an earlier run started.
    waiting = store.get_waiting_job_records(dataset.id)
    if waiting:
        print(f"[engine] {len(waiting)} job results of an earlier run wait.")
        store.write_result(dataset.id, runner.run_system_task("apply", waiting))

    while True:
        if stopping_condition_hook is not None and stopping_condition_hook():
            # Stop processing, because the stopping condition is True. The loop
            # writes nothing more, and the run record stays active.
            print(f"[engine] The loop of the run {run_id} stops.")
            return

        # 1. Plan. The loop requests a plan when the records change.
        plan_ind += 1
        plan = make_plan(
            run_id,
            workflow,
            store.get_records(dataset.id),
            store.get_applied_jobs(dataset.id),
        )
        print(f"[engine] Plan {plan_ind}: {plan=}")
        # The plan reads no state of the run, so it can hold a job that the run
        # started. The loop starts a job with one hash only one time in a run.
        job_records = store.get_job_records(run_id)
        started = {record.hash for record in job_records}
        running = [record for record in job_records if record.state in ("submitted", "running")]
        waiting = store.get_waiting_job_records(dataset.id)
        jobs = [job for job in plan.jobs if job.hash not in started]
        print(f"[engine] {len(running)} jobs run, {len(waiting)} job results wait.")

        # 2. The end. No job runs, no job result waits, and the plan holds no
        #    delete, no clear and no job that the loop can start.
        if not (plan.deletes or plan.clears or jobs or running or waiting):
            print("[engine] Nothing to start and no job runs.")
            store.end_run(run_id, "complete")
            return

        # 3. Delete and clear. Both start only when no job runs and no job result
        #    waits. Until then, the loop starts nothing from this plan.
        if (plan.deletes or plan.clears) and (running or waiting):
            print("[engine] The plan holds a delete or a clear. Wait for the jobs.")
            jobs = []
        elif plan.deletes or plan.clears:
            store.write_result(dataset.id, runner.run_system_task("delete", plan.deletes))
            store.write_result(dataset.id, runner.run_system_task("clear", plan.clears))

        # 4. Jobs. The new jobs start next to the jobs that still run. The loop
        #    writes the job records first, so that no process runs with no record.
        store.add_job_records(jobs)
        for job in jobs:
            runner.submit_job(job)

        # 5. Apply. The loop waits for the next jobs that end. Then the loop starts
        #    the apply on each job result that waits, while the other jobs still run.
        job_records = store.get_job_records(run_id)
        running = [record for record in job_records if record.state in ("submitted", "running")]
        if running:
            job_ids = [record.job_id for record in running]
            runner.wait_for_ended_jobs(job_ids, write_hook=store.write_update)
        waiting = store.get_waiting_job_records(dataset.id)
        if waiting:
            store.write_result(dataset.id, runner.run_system_task("apply", waiting))
        print()
