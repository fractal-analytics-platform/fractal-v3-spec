from _models import (
    Dataset,
    Job,
    Plan,
    Record,
    Step,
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
    step: Step,
    records: list[Record],
) -> Plan:
    plan = Plan(jobs=[Job(next(_JOB_ID)), Job(next(_JOB_ID))])
    return plan


def run(
    dataset: Dataset,
    workflow: Workflow,
    store: DatabaseInterface,
    runner: RunnerInterface,
    stopping_condition_hook: StoppingConditionHook | None = None,
):
    print()
    for step in workflow.steps:
        if stopping_condition_hook is not None and stopping_condition_hook():
            # Stop processing, because the stopping condition is True
            break
        print(f"[engine] Start processing step {step.ind}.")
        current_records = store.get_records(dataset.id)
        plan = make_plan(
            workflow,
            step,
            current_records,
        )
        planned_jobs = plan.jobs
        print(f"[engine] Produced {plan=}")

        # This is an example of how database operations may be pushed into
        # the runner, while keeping the runner db-independnet
        print("[engine] Start job submission")
        for job in planned_jobs:
            runner.submit_job(job)
        print("[engine] All jobs submitted, start retrieval phase.")
        runner.wait_for_jobs(write_hook=store.write_update)
        print("[engine] All jobs are complete, move to the next step.")
        print(f"[engine] End processing step {step.ind}.")
        print()
    print("[engine] End `run`")
