from typing import Any, override

from common import Job, RunnerInterface, Update, WriteHook


class Runner(RunnerInterface):
    _counter: int

    def __init__(self, config: Any):
        print(f"[runner] Initialize runner based on {config=}")
        self._counter = 0

    @override
    def execute_jobs(self, jobs: list[Job]) -> list[Update]:
        print(f"[runner] execute_jobs")
        return [Update(job_id=job.id) for job in jobs]

    @override
    def submit_job(self, job: Job, write_hook: WriteHook):
        print(f"[runner] submit_job for {job=}")
        update = Update(job.id)
        write_hook(update)
