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
    workflow: Workflow,
    records: list[Record],
    applied_jobs: set[str],
) -> Plan:
    # The plan is a pure function. It reads the records as they are now, and it
    # holds the jobs of every step that are ready.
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
                jobs.append(Job(id=next(_JOB_ID), hash=job_hash))
    # In this example the workflow requires every node, and no step is temporary.
    # A real plan names the nodes that the workflow no longer requires in `deletes`,
    # and the nodes of a temporary step that no later job needs in `clears`.
    return Plan(deletes=[], clears=[], jobs=jobs)


def run(
    dataset: Dataset,
    workflow: Workflow,
    store: DatabaseInterface,
    runner: RunnerInterface,
    stopping_condition_hook: StoppingConditionHook | None = None,
):
    print()
    round_ind = 0
    while True:
        if stopping_condition_hook is not None and stopping_condition_hook():
            # Stop processing, because the stopping condition is True
            break
        round_ind += 1
        print(f"[engine] Start round {round_ind}.")

        # 1. Plan
        plan = make_plan(
            workflow,
            store.get_records(dataset.id),
            store.get_applied_jobs(dataset.id),
        )
        print(f"[engine] Produced {plan=}")
        if not (plan.deletes or plan.clears or plan.jobs):
            print("[engine] The plan is empty, the run is complete.")
            break

        # 2. Delete
        store.write_result(dataset.id, runner.run_system_task("delete", plan.deletes))

        # 3. Clear
        store.write_result(dataset.id, runner.run_system_task("clear", plan.clears))

        # 4. Jobs
        # This is an example of how database operations may be pushed into
        # the runner, while keeping the runner db-independnet
        print("[engine] Start job submission")
        for job in plan.jobs:
            runner.submit_job(job)
        print("[engine] All jobs submitted, start retrieval phase.")
        runner.wait_for_jobs(write_hook=store.write_update)

        # 5. Apply
        store.write_result(dataset.id, runner.run_system_task("apply", plan.jobs))
        print(f"[engine] End round {round_ind}.")
        print()
    print("[engine] End `run`")
