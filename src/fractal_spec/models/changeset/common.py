"""The changeset shapes that every version shares."""

from pydantic import JsonValue

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.task.common import TaskRef


class Provenance(Model):
    """The provenance of a node: the task that made the node, with its
    parameters and its inputs. Every new node of a job has the same provenance."""

    task: TaskRef
    """The task that made the node."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the job."""

    nodes: dict[str, NodeRef | None]
    """The inputs of the job: the node of each node argument, by name."""
