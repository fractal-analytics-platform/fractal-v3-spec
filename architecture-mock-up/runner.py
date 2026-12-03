from typing import Any, override

from _models import Job, Record, Result, Update
from _protocols import RunnerInterface, WriteHook


class Runner(RunnerInterface):
    _jobs: dict[str, set[Job]]

    def __init__(self, config: Any):
        print(f"[runner] Initialize runner based on {config=}")
        self._jobs = {"running": set(), "complete": set()}

    @override
    def submit_job(self, job: Job) -> None:
        print(f"[runner] submit_job for {job=}")
        # We immediately mark this job as "complete", to simulate the fact
        # that it has been running on SLURM for a while and now it is over.
        self._jobs["complete"].add(job)

    @override
    def wait_for_jobs(self, write_hook: WriteHook) -> None:
        # Wait for running jobs, and process complete jobs
        while len(self._jobs["running"]) or len(self._jobs["complete"]):
            while self._jobs["complete"]:
                job = self._jobs["complete"].pop()
                print(f"[runner] Job {job.id} is complete, write its update to the db.")
                update = Update(job.id, state="done")
                write_hook(update)
        print("[runner] All jobs are over.")

    @override
    def cancel_job(self, job: Job) -> None:
        print(f"[runner] cancel_job for {job=}")
        self._jobs["running"].discard(job)

    @override
    def run_system_task(self, name: str, task_input: list) -> Result:
        # A system task is one process where the dataset is. It reads and writes
        # the dataset on disk, and returns what the application must store.
        print(f"[runner] run the system task {name} for {len(task_input)} items")
        if name != "apply":
            return Result(system_task=name, records=list(task_input), applied_jobs=[])
        # We simulate the apply: the scan saw the two nodes "A" and "B", and any
        # other job created one node.
        records = []
        for job in task_input:
            if job.hash == "scan":
                records.extend([Record("A"), Record("B")])
            else:
                records.append(Record(job.hash))
        return Result(
            system_task=name,
            records=records,
            applied_jobs=[job.hash for job in task_input],
        )
