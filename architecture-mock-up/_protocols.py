from typing import Protocol

from _models import Job, Record, Update


class WriteHook(Protocol):
    def __call__(self, update: Update) -> None: ...


class RunnerInterface(Protocol):
    def submit_job(self, job: Job) -> None: ...
    def wait_for_jobs(self, write_hook: WriteHook) -> None: ...


class DatabaseInterface(Protocol):
    def get_records(self, dataset_id: int) -> list[Record]: ...
    def write_update(self, update: Update) -> None: ...

class StoppingConditionHook(Protocol):
    def __call__(self) -> bool: ...
