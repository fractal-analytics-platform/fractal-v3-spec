from dataclasses import dataclass


@dataclass(frozen=True)
class Update:
    job_id: int


@dataclass(frozen=True)
class Step:
    ind: int


@dataclass(frozen=True)
class Record:
    dataset_id: int


@dataclass(frozen=True)
class Job:
    id: int


@dataclass(frozen=True)
class Plan:
    jobs: list[Job]


@dataclass(frozen=True)
class Dataset:
    id: int


@dataclass(frozen=True)
class Workflow:
    steps: list[Step]
