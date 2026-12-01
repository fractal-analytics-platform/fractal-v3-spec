"""The run shapes that every version shares."""

from pydantic import Field

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.task.common import Job


class JobNotMade(Model):
    """A job that the engine does not make, with the reason: a blocked job or a
    refused job."""

    primary: NodeRef
    """The primary node of the job."""

    reason: str
    """Why the engine does not make the job."""


class FrozenJob(Model):
    """A frozen job: a job that the engine does not make again, because a kept
    node comes from its nodes."""

    primary: NodeRef
    """The primary node of the job."""

    kept: NodeRef
    """A kept node that comes from the nodes of the job."""


class Plan(Model):
    """A plan: what the engine gives for one step, from the workflow and the
    records as they are now."""

    step: str | None = None
    """The id of the step. It is empty for the plan before the first step, which
    holds only deletes."""

    deletes: tuple[NodeRef, ...] = ()
    """The nodes to delete, before the jobs of the plan."""

    jobs: tuple[Job, ...] = ()
    """The jobs to run."""

    exist: tuple[NodeRef, ...] = ()
    """The primary node of each job that the engine does not make, because a
    node with the provenance of the job exists."""

    frozen: tuple[FrozenJob, ...] = ()
    """The frozen jobs."""

    skipped: tuple[NodeRef, ...] = ()
    """The primary node of each skipped job."""

    blocked: tuple[JobNotMade, ...] = ()
    """The blocked jobs."""

    refused: tuple[JobNotMade, ...] = ()
    """The jobs that the engine refuses."""


class StepPreview(Model):
    """The part of a preview for the nodes of one step."""

    step: str
    """The id of the step. The workflow can no longer have this step."""

    frozen: tuple[FrozenJob, ...] = ()
    """The frozen jobs that the workflow asks for with another provenance."""

    deleted: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes, with no job after the delete."""

    overwrite: tuple[NodeRef, ...] = ()
    """The nodes that a run deletes, and whose job runs again."""

    maybe_overwrite: tuple[NodeRef, ...] = ()
    """The nodes that a run can delete, when a new node changes the inputs of
    their job. The job then runs again."""


class Preview(Model):
    """A preview: what a run deletes and what a run leaves frozen, from the
    workflow and the records as they are now."""

    steps: tuple[StepPreview, ...] = ()
    """One part for each step with at least one node in a group."""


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

    exist: int = Field(ge=0)
    """The jobs that the engine did not make, because their nodes exist."""

    frozen: int = Field(ge=0)
    """The frozen jobs."""

    skipped: int = Field(ge=0)
    """The skipped jobs."""

    blocked: int = Field(ge=0)
    """The blocked jobs."""

    refused: int = Field(ge=0)
    """The jobs that the engine refused."""

    refused_changesets: int = Field(ge=0)
    """The changesets that the apply refused."""
