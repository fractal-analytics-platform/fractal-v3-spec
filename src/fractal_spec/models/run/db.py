"""The records of a run. The server stores them, and no disk holds them."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import Hash, NodeRef
from fractal_spec.models.run.common import RunRequest, ScanResult, StepCounts
from fractal_spec.models.workflow.common import Scan, Workflow

RunState = Literal["active", "complete", "incomplete", "stopped"]
JobState = Literal["submitted", "running", "done", "failed"]


class RunRecord(Model):
    """A run record: what the server knows about one run."""

    run: UUID
    """The id of the run."""

    dataset: str
    """The name of the dataset of the run, as in the dataset record."""

    request: RunRequest
    """The run request of the run."""

    workflow: Workflow
    """The workflow as it was when the run started."""

    state: RunState
    """``active`` while the run has not ended, and then the end state."""

    deleted: int = Field(default=0, ge=0)
    """The nodes that the delete removed in the run."""

    counts: tuple[StepCounts, ...] = ()
    """The counts of each step of the workflow, after the last round."""

    started: datetime
    """The time when the run started."""

    ended: datetime | None = None
    """The time when the run ended. A run that has not ended has none."""


class JobUpdate(Model):
    """A job update: what the runner returns when the state of a job changes."""

    job: UUID
    """The id of the job."""

    state: JobState
    """The new state of the job."""

    time: datetime
    """The time of the change."""

    error: str | None = None
    """The error text of a failed job."""


class JobRecord(Model):
    """A job record: what the server knows about one job of a run."""

    run: UUID
    """The id of the run."""

    job: UUID
    """The id of the job."""

    hash: Hash
    """The hash of the job. The loop starts one hash only one time in a run."""

    step: str
    """The id of the step of the job."""

    primary: NodeRef
    """The primary node of the job."""

    state: JobState
    """The state of the job. ``done`` and ``failed`` are the two end states."""

    error: str | None = None
    """A short text of the error of a failed job."""

    applied: bool = False
    """True when an apply read the job result of the job."""

    started: datetime | None = None
    """The time when the job started. A job that is ``submitted`` has none."""

    ended: datetime | None = None
    """The time when the job ended. A job that has not ended has none."""


class ProbeRecord(Model):
    """A probe record: what the server knows about one probe. It holds the scan
    result of the probe."""

    run: UUID
    """The id of the scan request that started the probe."""

    job: UUID
    """The id of the job of the probe."""

    hash: Hash
    """The hash of the job of the probe."""

    dataset: str
    """The name of the dataset of the probe, as in the dataset record."""

    scan: Scan
    """The scan as it was when the server accepted the scan request."""

    state: JobState
    """The state of the job of the probe."""

    error: str | None = None
    """A short text of the error of a failed probe."""

    applied: bool = False
    """True when an apply read the job result of the probe."""

    result: ScanResult | None = None
    """The scan result. A probe that is not applied has none."""

    started: datetime | None = None
    """The time when the probe started. A probe that is ``submitted`` has none."""

    ended: datetime | None = None
    """The time when the probe ended. A probe that has not ended has none."""


class StoredDelete(Model):
    """A stored delete: the nodes of a delete or of a clear, stored from before
    the system task starts until its result."""

    run: UUID | None = None
    """The id of the run that started the delete. A delete that a user starts
    has none."""

    dataset: str
    """The name of the dataset of the delete, as in the dataset record."""

    nodes: tuple[NodeRef, ...]
    """The nodes to delete, or the nodes of the clear."""

    clear: bool = False
    """True when the nodes are the nodes of a clear, and not of a delete."""
