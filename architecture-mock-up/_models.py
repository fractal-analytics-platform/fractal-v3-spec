from dataclasses import dataclass


@dataclass(frozen=True)
class Update:
    job_id: int
    state: str  # "submitted", "running", "done" or "failed"


@dataclass(frozen=True)
class Step:
    ind: int


@dataclass(frozen=True)
class Record:
    node: str  # e.g. "A" for a node of the scan, "A/step-0" for a node of a job


@dataclass(frozen=True)
class Job:
    id: int
    hash: str  # What the job creates. Two jobs with one hash are the same job.


@dataclass(frozen=True)
class Plan:
    deletes: list[Record]
    clears: list[Record]
    jobs: list[Job]


@dataclass(frozen=True)
class Result:
    # What a system task (apply, delete or clear) returns to the application.
    system_task: str
    records: list[Record]
    applied_jobs: list[str]


@dataclass(frozen=True)
class Dataset:
    id: int


@dataclass(frozen=True)
class Workflow:
    steps: list[Step]
