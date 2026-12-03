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

    step: str
    """The id of the step of the candidate."""

    primary: NodeRef
    """The candidate: the primary node that has no job."""

    reason: str
    """Why the candidate has no job."""


class StepState(Model):
    """The state of one step, as numbers, from the workflow and the records as
    they are now. A plan and a preview hold one for each step."""

    step: str
    """The id of the step."""

    jobs: int = Field(ge=0)
    """The jobs of the step that are ready now."""

    exist: int = Field(ge=0)
    """The jobs that the engine does not create, because an applied job with the
    same hash exists."""

    waiting: int = Field(ge=0)
    """The candidates that have no job, because an answer of a selection is not
    final."""

    blocked: int = Field(ge=0)
    """The blocked candidates."""

    refused: int = Field(ge=0)
    """The refused candidates."""

    closed: bool
    """True when the step is closed: no later apply can add a job to the step."""


class Plan(Model):
    """A plan: what the engine returns for one round, from the workflow and the
    records as they are now. It holds the work of every step that is ready."""

    deletes: tuple[NodeRef, ...] = ()
    """The nodes to delete, before the jobs of the plan."""

    clears: tuple[NodeRef, ...] = ()
    """The nodes of a temporary step whose data the clear removes, before the
    jobs of the plan."""

    jobs: tuple[Job, ...] = ()
    """The jobs to run. Each node of a job exists, and each answer of the
    selections of the job is final."""

    blocked: tuple[JobNotMade, ...] = ()
    """The blocked candidates: a required node argument gets no node."""

    refused: tuple[JobNotMade, ...] = ()
    """The refused candidates: the engine refuses the job."""

    steps: tuple[StepState, ...] = ()
    """The state of each step of the workflow, in the order of the workflow."""


class Preview(Model):
    """A preview: what a run does to the dataset, from the workflow and the
    records as they are now. A node is in one group only."""

    steps: tuple[StepState, ...] = ()
    """The state of each step of the workflow, in the order of the workflow."""

    deleted: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes, and that no job creates again."""

    overwrite: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes, and whose job runs again."""

    maybe_overwrite: tuple[NodeRef, ...] = ()
    """The nodes that a run can delete: an answer of a selection of their job is
    not final."""

    not_seen: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes and whose job runs again, when the node comes
    from a node of a scan that the last probe did not return. The job can fail."""

    foreign: tuple[NodeRef, ...] = ()
    """The foreign nodes whose data a run removes, because the run deletes a node
    whose folder holds them."""


class StepCounts(Model):
    """The counts of one step in one run: what the jobs of the run did, and the
    state of the step in the last plan of the run."""

    step: str
    """The id of the step."""

    done: int = Field(ge=0)
    """The jobs of the run that ended with a job result."""

    failed: int = Field(ge=0)
    """The failed jobs of the run."""

    refused_changesets: int = Field(ge=0)
    """The changesets that the apply refused."""

    exist: int = Field(ge=0)
    """The jobs of the step that are applied, in this run or before it."""

    waiting: int = Field(ge=0)
    """The candidates that have no job, because an answer of a selection is not
    final."""

    blocked: int = Field(ge=0)
    """The blocked candidates."""

    refused: int = Field(ge=0)
    """The refused candidates."""

    closed: bool
    """True when the step is closed in the last plan."""
