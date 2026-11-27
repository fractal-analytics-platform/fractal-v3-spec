"""The task shapes that every version and the server share."""

from uuid import UUID

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef, NodeType, OmeZarrVersion, ResolvedNodeRef

# --- what a task package declares --------------------------------------------


class Accepts(Model):
    """What a node argument accepts."""

    type: NodeType
    """The type of the node."""


class PrimaryArgument(Model):
    """The primary node argument of a task. A step runs one job for each node
    that it selects for the primary node argument, so it is never optional."""

    name: str
    """The name of the node argument."""

    accepts: Accepts
    """What the node argument accepts."""


class SecondaryArgument(Model):
    """One secondary node argument of a task."""

    accepts: Accepts
    """What the node argument accepts."""

    optional: bool = False
    """A job can leave an optional node argument without a node."""

    many: bool = False
    """The node argument takes a list of nodes. A job always gives a list, and
    the list is empty only when the node argument is optional."""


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

    primary: PrimaryArgument
    """The primary node argument of the task."""

    secondary: dict[str, SecondaryArgument] = Field(default_factory=dict)
    """The secondary node arguments of the task, by name."""

    parameters: dict[str, JsonValue]
    """The JSON Schema of the parameters of the task."""

    @model_validator(mode="after")
    def _a_name_is_one_node_argument(self):
        if self.primary.name in self.secondary:
            raise ValueError(f"{self.primary.name} is the primary and a secondary node argument")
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


class PrimaryNode(Model):
    """The node of the primary node argument, in a job and in a provenance."""

    name: str
    """The name of the primary node argument."""

    node: NodeRef
    """The node."""


class Job(Model):
    """A job: one run of a task on the nodes that the job gives it."""

    run: UUID
    """The id of the run of the job. The engine receives it."""

    job: UUID
    """The id of the job. The engine creates it when it makes the job."""

    step: str
    """The id of the step that the job is for."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version of the dataset. The task does not receive it."""

    dataset: str
    """The folder of the dataset. Each node reference is relative to it."""

    task: TaskRef
    """The task that the job runs."""

    command: str
    """The command that runs the task, from the task definition."""

    primary: PrimaryNode
    """The node of the primary node argument."""

    secondary: dict[str, NodeRef | tuple[NodeRef, ...] | None] = Field(default_factory=dict)
    """The node of each secondary node argument, by name. An optional node
    argument without a node is empty. A node argument that takes many nodes has
    a list, in the order of the paths and then of the ids."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task."""


# --- what a task receives ----------------------------------------------------


class ResolvedPrimaryNode(Model):
    """The node of the primary node argument, in a task input."""

    name: str
    """The name of the primary node argument."""

    node: ResolvedNodeRef
    """The node."""


class TaskInput(Model):
    """A task input: the document that the harness writes for the task of one
    job. The task reads it."""

    primary: ResolvedPrimaryNode
    """The node of the primary node argument."""

    secondary: dict[str, ResolvedNodeRef | tuple[ResolvedNodeRef, ...] | None] = Field(
        default_factory=dict
    )
    """The node of each secondary node argument, by name. An optional node
    argument without a node is empty. A node argument that takes many nodes has
    a list."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task."""
