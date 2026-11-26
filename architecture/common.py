from dataclasses import dataclass
from typing import Protocol


@dataclass
class Update:
    job_id: int


@dataclass
class Step:
    ind: int


@dataclass
class Record:
    dataset_id: int


@dataclass
class Job:
    id: int


@dataclass
class Plan:
    jobs: list[Job]


@dataclass
class Dataset:
    id: int


@dataclass
class Workflow:
    steps: list[Step]


class WriteHook(Protocol):
    def __call__(update: Update) -> None: ...


class RunnerInterface:
    def execute_jobs(self, jobs: list[Job]) -> list[Update]: ...

    def submit_job(
        self,
        job: Job,
        write_hook: WriteHook,
    ) -> list[Update]: ...


class DatabaseInterface:
    def write_update(self, update: Update) -> None: ...
    def get_records(self, dataset_id: int) -> list[Record]: ...
