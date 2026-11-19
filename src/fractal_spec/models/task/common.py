"""The task shapes that every version and the server share."""

from pydantic import JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef, NodeType, OmeZarrVersion, ResolvedNodeRef

# --- what a task package declares --------------------------------------------


class Accepts(Model):
    """What a node argument accepts."""

    type: NodeType
    """The type of the node."""


class NodeArgument(Model):
    """One node argument of a task."""

    accepts: Accepts
    """What the node argument accepts."""

    optional: bool = False
    """A job can leave an optional node argument without a node."""


class TaskDefinition(Model):
    """A task definition: what a task package declares about one task, for one
    OME-Zarr version. A task that writes two versions has two task definitions
    with the same name."""

    name: str
    """The name of the task in its task package."""

    command: str
    """The command that runs the task. The harness adds two arguments: the file
    of the task input and the file of the task output."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version that the task definition is for."""

    nodes: dict[str, NodeArgument]
    """The node arguments of the task, by name. One or more are not optional."""

    parameters: dict[str, JsonValue]
    """The JSON Schema of the parameters of the task."""

    @model_validator(mode="after")
    def _has_a_node_that_is_not_optional(self):
        if all(argument.optional for argument in self.nodes.values()):
            raise ValueError("a task needs a node argument that is not optional")
        return self


# --- what the framework runs -------------------------------------------------


class TaskRef(Model):
    """A task at one version of its task package."""

    package: str
    """The name of the task package."""

    name: str
    """The name of the task."""

    version: str
    """The version of the task package."""


class Job(Model):
    """A job: one run of a task on the nodes that the job gives it."""

    job: str
    """The id of the job."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version of the dataset. The task does not receive it."""

    dataset: str
    """The folder of the dataset. Each node reference is relative to it."""

    task: TaskRef
    """The task that the job runs."""

    command: str
    """The command that runs the task, from the task definition."""

    nodes: dict[str, NodeRef | None]
    """The node of each node argument, by name. An optional node argument
    without a node is empty."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task."""


# --- what a task receives ----------------------------------------------------


class TaskInput(Model):
    """A task input: the document that the harness writes for the task of one
    job. The task reads it."""

    nodes: dict[str, ResolvedNodeRef | None]
    """The node of each node argument, by name. An optional node argument
    without a node is empty."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task."""
