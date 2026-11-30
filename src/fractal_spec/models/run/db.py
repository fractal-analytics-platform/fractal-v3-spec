"""The records of a run. The server keeps them, and no disk holds them."""

from typing import Literal
from uuid import UUID

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.run.common import StepCounts

RunState = Literal["active", "complete", "incomplete", "stopped"]
JobState = Literal["submitted", "running", "done", "failed"]


class RunRecord(Model):
    """A run record: what the server knows about one run."""

    run: UUID
    """The id of the run."""

    state: RunState
    """``active`` while the run is not over, and then the end state."""

    counts: tuple[StepCounts, ...] = ()
    """The counts of each step that the run reached."""


class JobRecord(Model):
    """A job record: what the server knows about one job of a run."""

    run: UUID
    """The id of the run."""

    job: UUID
    """The id of the job."""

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


class StoredDelete(Model):
    """A stored delete: the list of a delete, kept from before the delete starts
    until its delete result."""

    run: UUID
    """The id of the run that started the delete."""

    nodes: tuple[NodeRef, ...]
    """The nodes to delete."""
