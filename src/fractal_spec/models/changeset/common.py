"""The changeset shapes that every version shares."""

from uuid import UUID

from pydantic import Field, JsonValue

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.task.common import PrimaryNode, TaskRef


class Provenance(Model):
    """The provenance of a node: the step and the task that created the node, with
    its parameters and its inputs. Every new node of a job has the same provenance."""

    step: str
    """The id of the step that created the node."""

    task: TaskRef
    """The task that created the node."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the job."""

    primary: PrimaryNode
    """The node of the primary node argument of the job."""

    secondary: dict[str, NodeRef | tuple[NodeRef, ...] | None] = Field(default_factory=dict)
    """The node, or the list of nodes, of each secondary node argument of the
    job, by name."""


class JobMark(Model):
    """The job mark of a node: the id of the run and the id of the job that created
    the node. The framework compares the two ids with nothing."""

    run: UUID
    """The id of the run."""

    job: UUID
    """The id of the job."""
