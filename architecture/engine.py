from typing import Protocol
from common import (
    DatabaseInterface,
    Dataset,
    Job,
    Plan,
    Record,
    RunnerInterface,
    Step,
    Workflow,
)

GLOBAL_JOB_ID_COUNTER = 0


def make_plan(
    workflow: Workflow,
    step: Step,
    records: list[Record],
) -> Plan:
    global GLOBAL_JOB_ID_COUNTER
    plan = Plan(jobs=[Job(GLOBAL_JOB_ID_COUNTER), Job(GLOBAL_JOB_ID_COUNTER + 1)])
    GLOBAL_JOB_ID_COUNTER += 2
    return plan


class StoppingConditionHook(Protocol):
    def __call__() -> bool: ...


def run(
    dataset: Dataset,
    workflow: Workflow,
    store: DatabaseInterface,
    runner: RunnerInterface,
    stopping_condition_hook: StoppingConditionHook | None = None,
):
    print("[engine] Start `run`")
    print()
    for step in workflow.steps:
        if stopping_condition_hook is not None and stopping_condition_hook():
            print("Stop processing, because the stopping condition is True.")
            break
        print(f"[engine] Start processing {step=}")
        current_records = store.get_records(dataset.id)
        plan = make_plan(
            workflow,
            step,
            current_records,
        )
        planned_jobs = plan.jobs
        print(f"[engine] Produced {plan=}")
        print()

        # Sequential version
        print("[engine] START Sequential job submission")
        updates = runner.execute_jobs(planned_jobs)
        for update in updates:
            store.write_update(update)
        print("[engine] END Sequential job submission")

        # Concurrent version with incremental updates
        # This is an example of how database operations may be pushed into
        # the runner, while keeping the runner db-independnet
        print("[engine] START Concurrent job submission")
        for job in planned_jobs:
            runner.submit_job(
                job,
                write_hook=store.write_update,
            )
        print("[engine] END Concurrent job submission")
        print()
        print(f"[engine] End processing {step=}")
        print()
    print("[engine] End `run`")
