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
    run_id: int  # The run of the job, or the scan request of the job of a scan.
    id: int
    hash: str  # What the job creates. Two jobs with one hash are the same job.


@dataclass(frozen=True)
class RunRecord:
    # What the database holds for a run. One dataset has one active run at most.
    id: int
    dataset_id: int
    state: str  # "active", and then "complete", "incomplete" or "stopped"


@dataclass(frozen=True)
class JobRecord:
    # What the database holds for a job that a run started.
    run_id: int
    job_id: int
    hash: str
    state: str  # "submitted", "running", "done" or "failed"
    applied: bool = False  # True when an apply read the job result, also if it refused it.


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
