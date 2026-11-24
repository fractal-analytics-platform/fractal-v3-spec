"""The changeset shapes that every version shares."""

from pydantic import Field, JsonValue

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.task.common import PrimaryNode, TaskRef


class Provenance(Model):
    """The provenance of a node: the step and the task that made the node, with
    its parameters and its inputs. Every new node of a job has the same provenance."""

    step: str
    """The id of the step that made the node."""

    task: TaskRef
    """The task that made the node."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the job."""

    primary: PrimaryNode
    """The node of the primary node argument of the job."""

    secondary: dict[str, NodeRef | tuple[NodeRef, ...] | None] = Field(default_factory=dict)
    """The node, or the list of nodes, of each secondary node argument of the
    job, by name."""
