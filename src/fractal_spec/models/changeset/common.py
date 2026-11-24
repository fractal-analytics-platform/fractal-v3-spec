"""The changeset shapes that every version shares."""

from pydantic import Field, JsonValue

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.task.common import PrimaryNode, TaskRef


class Provenance(Model):
    """The provenance of a node: the task that made the node, with its parameters
    and its inputs. Every new node of a job has the same provenance. The provenance
    holds nothing of the workflow."""

    task: TaskRef
    """The task that made the node."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the job."""

    primary: PrimaryNode
    """The node of the primary node argument of the job."""

    secondary: dict[str, NodeRef | None] = Field(default_factory=dict)
    """The node of each secondary node argument of the job, by name."""
