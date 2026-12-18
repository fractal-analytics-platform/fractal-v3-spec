"""The records of a run. The server stores them, and no disk holds them."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fractal_spec.models.apply.common import JobToApply
from fractal_spec.models.base import Count, DatasetName, Model, StepId
from fractal_spec.models.node.common import Hash, NodeRef
from fractal_spec.models.run.common import ScanResult, StepCounts
from fractal_spec.models.workflow.common import Scan, Workflow

RunState = Literal["active", "complete", "incomplete", "stopped"]
"""The state of a run: ``active``, or one of the three end states."""

JobState = Literal["submitted", "running", "done", "failed"]
"""The state of a job, as the runner returns it."""

JobRecordState = Literal["submitted", "running", "failed", "done", "refused", "applied"]
"""The state of a job record or of a probe record. ``applied`` and ``refused``
say what the apply did with the job result."""


class RunRecord(Model):
    """A run record: what the server knows about one run."""

    run: UUID
    """The id of the run."""

    dataset: DatasetName
    """The name of the dataset of the run, as in the dataset record."""

    workflow: Workflow
    """The workflow as it was when the run started."""

    state: RunState
    """``active`` while the run has not ended, and then the end state."""

    deleted: Count = 0
    """The nodes that the delete removed in the run."""

    counts: tuple[StepCounts, ...] = ()
    """The counts of each step of the workflow, after the last plan."""

    started: datetime
    """The time when the run started."""

    ended: datetime | None = None
    """The time when the run ended. A run that has not ended has none."""


class JobUpdate(Model):
    """A job update: the state of one job, as the runner returns it."""

    job: UUID
    """The id of the job."""

    state: JobState
    """The state of the job."""

    started: datetime | None = None
    """The time when the process started. A job with no process has none."""

    ended: datetime | None = None
    """The time when the job ended. A job that has not ended has none."""

    error: str | None = None
    """The error text of a failed job."""


class JobRecordBase(Model):
    """What a job record and a probe record share: the ids, the hash and the
    state of one job."""

    run: UUID
    """The id of the run. For a probe, the id of the scan request that started
    the probe."""

    job: UUID
    """The id of the job."""

    hash: Hash
    """The hash of the job. The loop starts one hash only one time in a run."""

    state: JobRecordState
    """The state of the record. ``done`` means that the job result waits for its
    apply."""

    error: str | None = None
    """A short text of the error of a failed job."""

    started: datetime | None = None
    """The time when the job started. A job whose process did not start has none."""

    ended: datetime | None = None
    """The time when the job ended. A job that has not ended has none."""


class JobRecord(JobRecordBase):
    """A job record: what the server knows about one job of a run."""

    step: StepId
    """The id of the step of the job."""

    primary: NodeRef
    """The primary node of the job."""

    to_apply: JobToApply | None = None
    """The entry of the apply input for the job. The server stores it until the
    apply of the job."""


class ProbeRecord(JobRecordBase):
    """A probe record: what the server knows about one probe. It holds the scan
    result of the probe."""

    dataset: DatasetName
    """The name of the dataset of the probe, as in the dataset record."""

    scan: Scan
    """The scan as it was when the server accepted the scan request."""

    result: ScanResult | None = None
    """The scan result. Only a probe record that is ``applied`` has one."""


class StoredDelete(Model):
    """A stored delete: the nodes of a delete or of a clear, stored from before
    the system task starts until its result."""

    run: UUID | None = None
    """The id of the run that started the delete. A delete that a user starts
    has none."""

    dataset: DatasetName
    """The name of the dataset of the delete, as in the dataset record."""

    nodes: tuple[NodeRef, ...]
    """The nodes to delete, or the nodes of the clear."""

    system_task: Literal["delete", "clear"]
    """The system task that the nodes are for."""
