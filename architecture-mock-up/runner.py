from typing import Any, override

from _models import Job, Update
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
                update = Update(job.id)
                write_hook(update)
        print("[runner] All jobs are over.")
