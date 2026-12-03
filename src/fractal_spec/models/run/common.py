"""The run shapes that every version shares."""

from pydantic import Field

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.task.common import Job


class RunRequest(Model):
    """A run request: what a user sends to the server to start a run."""

    dataset: str
    """The name of the dataset. The run uses the workflow of the dataset."""


class ScanRequest(Model):
    """A scan request: what a user sends to the server to start a probe of each
    scan that it names."""

    dataset: str
    """The name of the dataset. The scans are scans of the workflow of the dataset."""

    scans: tuple[str, ...] = Field(min_length=1)
    """The ids of the scans that probe."""


class ScanResult(Model):
    """A scan result: what one probe changed in the list of its scan."""

    scan: str
    """The id of the scan."""

    new: tuple[NodeRef, ...] = ()
    """The nodes that the probe added to the list."""

    changed: tuple[NodeRef, ...] = ()
    """The nodes that the probe replaced: the list had a node with the same node
    reference and another hash."""

    same: int = Field(ge=0)
    """The nodes of the list that the probe returned with the same hash."""

    not_seen: tuple[NodeRef, ...] = ()
    """The nodes of the list that the probe did not return. They stay in the
    list."""


class JobNotMade(Model):
    """A candidate that has no job, with the reason: an input is absent, or the
    engine refuses the job."""

    primary: NodeRef
    """The candidate: the primary node that has no job."""

    reason: str
    """Why the candidate has no job."""


class FrozenJob(Model):
    """A frozen job: a job that the engine does not create again, because a
    kept node comes from its nodes."""

    primary: NodeRef
    """The primary node of the job."""

    kept: NodeRef
    """A kept node that comes from the nodes of the job."""


class Plan(Model):
    """A plan: what the engine returns for one step, from the workflow and the
    records as they are now."""

    step: str | None = None
    """The id of the step. It is empty for the plan before the first step, which
    holds only deletes."""

    deletes: tuple[NodeRef, ...] = ()
    """The nodes to delete, before the jobs of the plan."""

    refills: tuple[Job, ...] = ()
    """The jobs that create a buried node again, because a job of the plan takes
    the node. They run before the jobs of the plan, in this order."""

    jobs: tuple[Job, ...] = ()
    """The jobs to run."""

    exist: tuple[NodeRef, ...] = ()
    """The primary node of each job that the engine does not create, because a
    node with the provenance of the job exists."""

    frozen: tuple[FrozenJob, ...] = ()
    """The frozen jobs."""

    blocked: tuple[JobNotMade, ...] = ()
    """The blocked candidates: a required node argument gets no node."""

    refused: tuple[JobNotMade, ...] = ()
    """The refused candidates: the engine refuses the job."""


class StepPreview(Model):
    """The part of a preview for the nodes of one step."""

    step: str
    """The id of the step. The workflow can no longer have this step."""

    jobs: int = Field(default=0, ge=0)
    """The jobs that the plan of the step holds, from the records as they are
    now. A step after a step with jobs can have more."""

    refills: int = Field(default=0, ge=0)
    """The refills that the plan of the step holds, from the records as they
    are now."""

    frozen: tuple[FrozenJob, ...] = ()
    """The frozen jobs that the workflow requires with another provenance."""

    deleted: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes, with no job after the delete."""

    overwrite: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes, and whose job runs again."""

    buried: tuple[NodeRef, ...] = ()
    """The nodes of a temporary step whose data a complete run removes."""

    maybe_overwrite: tuple[NodeRef, ...] = ()
    """The nodes that a run can delete, when a new node changes the inputs of
    their job. The job then runs again."""


class Preview(Model):
    """A preview: what a run deletes and what a run leaves frozen, from the
    workflow and the records as they are now."""

    steps: tuple[StepPreview, ...] = ()
    """One part for each step with at least one job or one node in a group."""


class StepCounts(Model):
    """The counts of one step in one run."""

    step: str
    """The id of the step."""

    deleted: int = Field(ge=0)
    """The nodes that the delete removed for the plan of the step."""

    done: int = Field(ge=0)
    """The jobs that ran and have a job result."""

    failed: int = Field(ge=0)
    """The failed jobs."""

    refilled: int = Field(default=0, ge=0)
    """The refills that ran for the plan of the step."""

    exist: int = Field(ge=0)
    """The jobs that the engine did not create, because their nodes exist."""

    frozen: int = Field(ge=0)
    """The frozen jobs."""

    blocked: int = Field(ge=0)
    """The blocked candidates."""

    refused: int = Field(ge=0)
    """The refused candidates."""

    refused_changesets: int = Field(ge=0)
    """The changesets that the apply refused."""
