"""The task shapes that every version and the server share."""

import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import AbsoluteFolder, Model, OutputName, ScanId, StepId
from fractal_spec.models.node.common import (
    Bound,
    Hash,
    NodeRef,
    NodeType,
    OmeZarrVersion,
    ResolvedNodeRef,
    Value,
)
from fractal_spec.models.selection.common import AttributeWhere

Parameters = dict[str, JsonValue]
"""The values of the parameters of a task, by name."""

ParameterSchema = dict[str, JsonValue]
"""The JSON Schema of the parameters of a task."""

# --- what a task package declares --------------------------------------------

TEMPLATE = re.compile(r"(?:[^{}]|\{[A-Za-z_][A-Za-z0-9_]*(?:\.name)?\})*")
"""The grammar of a template: text, and ``{x}`` where ``x`` is the name of a
parameter or ``<node argument>.name``. No nesting, no filter, no literal brace."""


class Accepts(Model):
    """What a node argument accepts."""

    type: NodeType
    """The type of the node."""

    role: str | None = None
    """The role of the node. When it is empty, the node argument accepts every
    role."""

    where: AttributeWhere = ()
    """The condition on the node record."""


class SameAs(Model):
    """One default node: the primary node."""

    same_as: str
    """The name of the primary node argument."""


class ParentOf(Model):
    """One default node: the parent of the primary node."""

    parent_of: str
    """The name of the primary node argument."""


class AncestorOf(Model):
    """One default node: the nearest ancestor of the primary node that has a
    role."""

    ancestor_of: str
    """The name of the primary node argument."""

    role: str
    """The role of the ancestor."""


Default = SameAs | ParentOf | AncestorOf
"""The default node of a secondary node argument: one relation in the tree, from
the primary node. A step can bind another node."""


class PrimaryArgument(Model):
    """The primary node argument of a task. A step runs one job for each node
    that it selects for the primary node argument, so it is never optional."""

    name: str
    """The name of the node argument."""

    description: str | None = None
    """A text for a user."""

    accepts: Accepts
    """What the node argument accepts."""

    writable: bool = False
    """True when the node can get a new node inside."""


class SecondaryArgument(Model):
    """One secondary node argument of a task."""

    description: str | None = None
    """A text for a user."""

    accepts: Accepts
    """What the node argument accepts."""

    optional: bool = False
    """A job can leave an optional node argument without a node."""

    many: bool = False
    """The node argument takes a list of nodes. A job always has a list, and
    the list is empty only when the node argument is optional."""

    writable: bool = False
    """True when the node can get a new node inside."""

    default: Default | None = None
    """The node of the node argument when the step binds none."""

    @model_validator(mode="after")
    def _a_list_of_nodes_is_not_writable_and_has_no_default(self):
        if self.many and (self.writable or self.default is not None):
            raise ValueError(
                "a node argument that takes many nodes is not writable, with no default"
            )
        return self


class OutputBase(Model):
    """What every output has: the type and the role of its nodes."""

    description: str | None = None
    """A text for a user."""

    type: NodeType
    """The type of the node. ``auxiliary`` is a node that is a small JSON value
    and has no folder."""

    role: str
    """The role of the node."""

    foreign: bool = False
    """True when the task does not write the data of the node. The apply checks
    that the data is there."""

    @model_validator(mode="after")
    def _an_auxiliary_node_has_no_data(self):
        if self.type == "auxiliary" and self.foreign:
            raise ValueError("an auxiliary node has no data, so it is not foreign")
        return self


class ExactBase(OutputBase):
    """What every exact output has: the name and the path of its one node."""

    promise: Literal["exact"]
    """The form of the output."""

    name: str
    """The name of the node, a template."""

    path: str | None = None
    """The folder of the node, a template. The folder is relative to the node of
    ``in``, and to the dataset for a scan task. Only an auxiliary node has none."""

    @model_validator(mode="after")
    def _only_an_auxiliary_node_has_no_path(self):
        if (self.type == "auxiliary") != (self.path is None):
            raise ValueError("an exact output has a path, and an auxiliary node has none")
        return self


class MaybeBase(OutputBase):
    """What every maybe output has."""

    promise: Literal["maybe"]
    """The form of the output."""


class InArgument(Model):
    """What an output of a task adds: the node argument that holds its nodes. An
    output of a scan task has none."""

    in_: str = Field(alias="in")
    """The name of a writable node argument. The node goes inside the node of this
    node argument. A node of a maybe output can also go inside another new node
    of the same job."""


class ExactOutput(InArgument, ExactBase):
    """An exact output: the task creates exactly one node, and the task
    definition states its name and its path before the job runs."""


class MaybeOutput(InArgument, MaybeBase):
    """A maybe output: the task creates no node, one node or many nodes of this
    type and role. The task gives each name and each path when it runs."""


class ScanExactOutput(ExactBase):
    """An exact output of a scan task: each probe returns exactly one node with
    this name and this path. The changeset of the node names the node that it
    goes inside."""


class ScanMaybeOutput(MaybeBase):
    """A maybe output of a scan task: a probe returns no node, one node or many
    nodes of this type and role."""


Output = Annotated[ExactOutput | MaybeOutput, Field(discriminator="promise")]
"""An output of a task. The field ``promise`` says which form it has."""

ScanOutput = Annotated[ScanExactOutput | ScanMaybeOutput, Field(discriminator="promise")]
"""An output of a scan task. The field ``promise`` says which form it has."""


class Resources(Model):
    """What one job of a task needs, for the runner."""

    cpus_per_task: int | None = None
    """The number of CPUs."""

    mem: int | None = None
    """The memory, in megabytes."""

    needs_gpu: bool = False
    """True when the job needs a GPU."""


class TaskBase(Model):
    """What a task definition and a scan task share."""

    name: str
    """The name of the task in its task package."""

    description: str | None = None
    """A short text for a user."""

    docs_info: str | None = None
    """A longer text for a user, in Markdown."""

    command: str
    """The command that runs the task. The harness adds two arguments: the file
    of the task input, or of the scan input, and the file of the task output."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version that the definition is for."""

    resources: Resources | None = None
    """What one job of the task needs."""

    parameters: ParameterSchema
    """The JSON Schema of the parameters of the task."""

    other_outputs: bool
    """True when the task can create a node that ``outputs`` does not declare."""


def _refuse_a_template(outputs, parameters: ParameterSchema, nodes: set[str], known: str):
    """Raise an error when a template of an exact output has a wrong brace, or
    reads a name that is not in ``nodes`` and not a required parameter that is a
    string or an integer. A part of the schema that has the wrong JSON type
    counts as absent."""
    properties = parameters.get("properties")
    properties = properties if isinstance(properties, dict) else {}
    required = parameters.get("required")
    required = required if isinstance(required, list) else []
    for name, output in outputs.items():
        if not isinstance(output, ExactBase):
            continue
        for template in (output.name, output.path or ""):
            if not TEMPLATE.fullmatch(template):
                raise ValueError(f"the output {name} has a template with a wrong brace")
            for read in re.findall(r"\{(.*?)\}", template):
                if read in nodes:
                    continue
                declared = properties.get(read)
                kind = declared.get("type") if isinstance(declared, dict) else None
                if read not in required or kind not in ("string", "integer"):
                    raise ValueError(f"the output {name} reads {read}, which is not {known}")


class TaskDefinition(TaskBase):
    """A task definition: what a task package declares about one task, for one
    OME-Zarr version. A task that writes two versions has two task definitions
    with the same name."""

    primary: PrimaryArgument
    """The primary node argument of the task."""

    secondary: dict[str, SecondaryArgument] = Field(default_factory=dict)
    """The secondary node arguments of the task, by name."""

    outputs: dict[OutputName, Output] = Field(default_factory=dict)
    """The outputs of the task, by name."""

    @model_validator(mode="after")
    def _a_name_is_one_node_argument(self):
        if self.primary.name in self.secondary:
            raise ValueError(f"{self.primary.name} is the primary and a secondary node argument")
        return self

    @model_validator(mode="after")
    def _a_default_names_the_primary_node_argument(self):
        for name, argument in self.secondary.items():
            match argument.default:
                case (
                    SameAs(same_as=named)
                    | ParentOf(parent_of=named)
                    | AncestorOf(ancestor_of=named)
                ):
                    if named != self.primary.name:
                        raise ValueError(
                            f"the default of {name} does not name the primary node argument"
                        )
        return self

    @model_validator(mode="after")
    def _an_output_goes_inside_a_writable_node_argument(self):
        writable = {name for name, argument in self.secondary.items() if argument.writable}
        if self.primary.writable:
            writable.add(self.primary.name)
        for name, output in self.outputs.items():
            if output.in_ not in writable:
                raise ValueError(
                    f"the output {name} is in {output.in_}, not a writable node argument"
                )
        return self

    @model_validator(mode="after")
    def _a_template_reads_what_the_engine_knows(self):
        # A template reads the name of a node argument that always has one node,
        # or a parameter that the schema requires as a string or an integer.
        nodes = {self.primary.name + ".name"}
        for name, argument in self.secondary.items():
            if not argument.many and not argument.optional:
                nodes.add(name + ".name")
        _refuse_a_template(
            self.outputs,
            self.parameters,
            nodes,
            "the name of a node argument and not a required parameter that is a string or an integer",
        )
        return self


class ScanTask(TaskBase):
    """A scan task: a task that looks at the outside of the dataset and takes no
    node. It has one definition for each OME-Zarr version that it writes."""

    outputs: dict[OutputName, ScanOutput] = Field(default_factory=dict)
    """The outputs of the scan task, by name."""

    @model_validator(mode="after")
    def _a_template_reads_a_required_parameter(self):
        # A scan task has no node argument, so a template reads only a parameter
        # that the schema requires as a string or an integer.
        _refuse_a_template(
            self.outputs,
            self.parameters,
            set(),
            "a required parameter that is a string or an integer",
        )
        return self


class Manifest(Model):
    """A manifest: what a task package declares about itself. The server reads
    it when a user registers the task package."""

    package: str
    """The name of the task package."""

    version: str
    """The version of the task package. Every task and every scan task of the
    package has it."""

    tasks: tuple[TaskDefinition, ...]
    """The task definitions. A task has one for each OME-Zarr version that it
    writes."""

    scan_tasks: tuple[ScanTask, ...] = ()
    """The scan tasks. A scan task has one definition for each OME-Zarr version
    that it writes."""

    @model_validator(mode="after")
    def _a_task_has_one_definition_for_a_version(self):
        seen = [(task.name, task.ome_zarr_version) for task in self.tasks]
        if len(set(seen)) != len(seen):
            raise ValueError("a task has two task definitions for one OME-Zarr version")
        seen = [(task.name, task.ome_zarr_version) for task in self.scan_tasks]
        if len(set(seen)) != len(seen):
            raise ValueError("a scan task has two definitions for one OME-Zarr version")
        return self

    @model_validator(mode="after")
    def _a_name_is_a_task_or_a_scan_task(self):
        both = {task.name for task in self.tasks} & {task.name for task in self.scan_tasks}
        if both:
            raise ValueError(f"{min(both)} is a task and a scan task")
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


class JobNode(NodeRef):
    """One node of a job: its node reference, with what the harness needs of its
    node record."""

    hash: Hash
    """The hash of the node. The harness writes it in the provenance."""

    value: Value | None = None
    """The value of an auxiliary node. It is empty for every other node."""


class PrimaryNode(Model):
    """The node of the primary node argument, in a job."""

    name: str
    """The name of the primary node argument."""

    node: JobNode
    """The node."""


class JobBase(Model):
    """What a job and the job of a probe share."""

    run: UUID
    """The id of the run of the job. The engine receives it. For a probe, it is
    the id of the scan request that started the probe."""

    job: UUID
    """The id of the job. The engine creates it when it creates the job. For a
    probe, the server creates it when it accepts the scan request."""

    hash: Hash
    """The hash of the job: the hash of the provenance that its nodes get."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version of the dataset. The task does not receive it."""

    dataset_folder: AbsoluteFolder
    """The folder of the dataset. Each node reference is relative to it."""

    task: TaskRef
    """The task that the job runs. For a probe, the scan task."""

    command: str
    """The command that runs the task, from the definition of the task."""

    exact: tuple[OutputName, ...] = ()
    """The names of the exact outputs of the task. The harness writes no path key
    for a node of one of them."""

    parameters: Parameters
    """The values of the parameters of the task."""


class Job(JobBase):
    """A job: one execution of a task on the nodes that the job names."""

    step: StepId
    """The id of the step that the job is for."""

    primary: PrimaryNode
    """The node of the primary node argument."""

    secondary: dict[str, Bound[JobNode]] = Field(default_factory=dict)
    """The node of each secondary node argument, by name. An optional node
    argument without a node is empty. A node argument that takes many nodes has
    a list, in the order of the paths and then of the ids."""


class ProbeJob(JobBase):
    """The job of a probe: one execution of a scan task for a scan. It names no
    step and no node."""

    scan: ScanId
    """The id of the scan that the job is for."""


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

    secondary: dict[str, Bound[ResolvedNodeRef]] = Field(default_factory=dict)
    """The node of each secondary node argument, by name. An optional node
    argument without a node is empty. A node argument that takes many nodes has
    a list."""

    parameters: Parameters
    """The values of the parameters of the task."""


class ScanInput(Model):
    """A scan input: the document that the harness writes for the scan task of
    one probe. It holds no node."""

    dataset_folder: AbsoluteFolder
    """The absolute folder of the dataset."""

    parameters: Parameters
    """The values of the parameters of the scan task."""


# --- what the predictor reads and returns ------------------------------------


class KnownNode(NodeRef):
    """What the predictor needs from the node record of one node."""

    type: NodeType
    """The type of the node."""

    name: str
    """The name of the node."""

    role: str | None = None
    """The role of the node."""

    hash: Hash
    """The hash of the node."""


class KnownPrimaryNode(Model):
    """The node of the primary node argument, in a predict request."""

    name: str
    """The name of the primary node argument."""

    node: KnownNode
    """The node."""


class PredictRequest(Model):
    """A predict request: what the predictor reads for one job that did not run
    yet. It holds no folder of a dataset, and the predictor opens no file."""

    task: TaskRef
    """The task of the job, as the step names it."""

    definition: TaskDefinition
    """The task definition of the task."""

    parameters: Parameters
    """The values of the parameters, as the step writes them."""

    primary: KnownPrimaryNode
    """The node of the primary node argument."""

    ancestors: tuple[KnownNode, ...] = ()
    """The nodes above the primary node, from its parent to the dataset. A
    default reads them."""

    secondary: dict[str, Bound[KnownNode]] = Field(default_factory=dict)
    """The node of each secondary node argument that the step binds, by name."""

    @model_validator(mode="after")
    def _the_definition_is_the_definition_of_the_task(self):
        if self.definition.name != self.task.name:
            raise ValueError(f"the task definition is not the definition of {self.task.name}")
        return self

    @model_validator(mode="after")
    def _the_primary_node_has_the_name_of_the_primary_node_argument(self):
        if self.primary.name != self.definition.primary.name:
            raise ValueError(f"{self.primary.name} is not the primary node argument of the task")
        return self


class PredictedNode(Model):
    """The node of one exact output, before the job runs."""

    type: NodeType
    """The type of the node."""

    role: str
    """The role of the node."""

    name: str
    """The name of the node: the filled template."""

    path: str | None = None
    """The folder of the node, relative to the dataset. An auxiliary node has
    none."""

    parent: NodeRef
    """The node that the new node goes inside."""

    hash: Hash
    """The hash of the node."""


class Prediction(Model):
    """A prediction: what the job would create, as far as the task definition
    states it."""

    type: Literal["prediction"]
    """The kind of the answer of the predictor."""

    parameters: Parameters
    """The values of the parameters, with each template filled. The job and the
    provenance hold these values."""

    secondary: dict[str, Bound[NodeRef]] = Field(default_factory=dict)
    """The node of each secondary node argument, by name: the node that the step
    binds, or the node of the default."""

    job_hash: Hash
    """The hash of the job."""

    outputs: dict[OutputName, PredictedNode] = Field(default_factory=dict)
    """The node of each exact output, by the name of the output."""

    maybe: tuple[OutputName, ...] = ()
    """The names of the maybe outputs. The predictor cannot state their nodes."""

    readable: tuple[str, ...] = ()
    """The names that a template of this task can read. A user interface
    suggests them."""


class PredictRefusal(Model):
    """What the predictor returns when it cannot predict the job."""

    type: Literal["refusal"]
    """The kind of the answer of the predictor."""

    text: str
    """Why the predictor refuses, as a text for a user."""
