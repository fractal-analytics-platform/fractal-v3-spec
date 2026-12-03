# Task

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `TaskDefinition`, `PrimaryArgument`, `SecondaryArgument`, `Accepts`, `Default`, `Resources` | [`task-definition`](../schemas/task-definition.schema.json) |
| | | `Job`, `PrimaryNode`, `JobNode`, `TaskRef` | [`job`](../schemas/job.schema.json) |
| | | `TaskInput`, `ResolvedPrimaryNode` | [`task-input`](../schemas/task-input.schema.json) |

The resolved node reference, `ResolvedNodeRef`, is a shape of the [node](node.md)
chapter.

The shapes are the same for every OME-Zarr version. A task definition is for one
version.

## Purpose

A task developer writes a task that takes nodes and parameters as input (T1). The
developer needs a small interface: what to declare about the task, and what the task
receives when it runs.

This chapter defines the task definition and the job. The task definition is what a
task package declares about one task, for one OME-Zarr version. The job is what the
engine creates for one execution of a task.

Three readers use this chapter. The implementer of the engine creates the job. The
implementer of the harness writes the task input and runs the task. A task developer
follows the task input and the contract of a task.

This chapter covers the input of a task only. The [changeset](changeset.md) chapter
defines what a task returns. Four pages are parts of this chapter: the
[output](output.md), the [scan](scan.md), the [converter](converter.md) and the
[task package](task-package.md).

## Mechanism

### The task definition

A task is a command-line program. The command is the line that starts the task. Each
node that the task takes is a node argument with a name. Each other value that the task
takes is a parameter. The parameters of a task are one JSON object.

The task definition declares nine facts:

- the name of the task,
- the command that runs the task,
- the OME-Zarr version that the task definition is for,
- the primary node argument: its name, what it accepts, and if it is writable,
- each secondary node argument: what it accepts, if it is optional, if it takes many
  nodes, if it is writable, and its default node,
- the parameters, as one JSON Schema,
- each output of the task, see [output](output.md),
- if the task can create a node that no output declares,
- texts for a user, and the resources of one job.

A node argument accepts one node type, and can name one role. It can also hold
predicates on the node record, with the forms of a [selection](selection.md). The task
developer says what an input is, and not where it comes from (T5). In 1.x an image and
a label are both a `multiscale`, and the role tells them apart:

```python
Accepts(type="multiscale", role="label")
```

A task has exactly one primary node argument, the unit of work of the task: a step
runs one job for each node of the primary node argument. The primary node argument is
never optional, so a task always has an input. Every other node argument is a secondary
node argument.

A secondary node argument takes one node. It can take many nodes, for example every table
of a plate. Then a job has a list of nodes, in the order of their paths, and then of
their ids. The list is empty only when the node argument is optional.

A writable node argument is a node argument whose node can get a new node inside. Each
output names the writable node argument that its node goes inside. The primary node
argument can be writable: in 0.5 a label goes inside its image.

A secondary node argument that takes one node can have a default node. The default
node is one relation in the tree, from the primary node:

- `same_as`: the primary node,
- `parent_of`: the parent of the primary node,
- `ancestor_of` with a role: the nearest ancestor of the primary node that has the role.

A step can bind another node to the node argument. When the step binds no node and
the default finds none, the node argument has no node.

A task definition can hold a `description` of the task, of each node argument and of
each output, and a longer text in `docs_info`. The texts are for a user. The
`resources` are the number of CPUs, the memory in megabytes, and if one job needs a
GPU. The resources are for the runner.

A task definition is for one OME-Zarr version, because the types of the nodes and the
node arguments of a task can differ between versions. A task that writes two versions
has two task definitions with the same name. This is the definition of `segment` for
1.x:

```json
{
  "name": "segment",
  "description": "Segment the nuclei of one image.",
  "command": "segment",
  "ome_zarr_version": "1.0",
  "resources": {"cpus_per_task": 4, "mem": 16000, "needs_gpu": false},
  "primary": {"name": "image", "accepts": {"type": "multiscale", "role": "image"}},
  "secondary": {
    "container": {"accepts": {"type": "collection"}, "writable": true,
                  "default": {"parent_of": "image"}}
  },
  "parameters": {"type": "object", "required": ["label_name"],
                 "properties": {"label_name": {"type": "string"},
                                "threshold": {"type": "number"}}},
  "outputs": {
    "label": {"promise": "exact", "type": "multiscale", "role": "label",
              "in": "container",
              "name": "{image.name}_{label_name}",
              "path": "{image.name}_{label_name}.zarr"}
  },
  "other_outputs": false
}
```python
TaskDefinition(
    name="describe",
    command="describe",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="image", accepts=Accepts(type="multiscale")),
    secondary={
        "well": SecondaryArgument(accepts=Accepts(type="collection"), optional=True),
    },
    parameters={"type": "object", "properties": {"word": {"type": "string"}}},
)
```

### The job

A job is one execution of a task. The job names the task and its command, the OME-Zarr
version, the folder of the dataset, one node for each node argument, and the values of
the parameters. The version in the job is for the harness. The task reads the version
from its input, see "The task input".

The engine creates a job from three sources: the task definition for the OME-Zarr version
of the dataset, the dataset record, and one node record for each node argument. The job
takes the folder and the OME-Zarr version from the dataset record. The engine reads the
type of each node from its node record and not from the disk, so the engine opens no
file.

The job also has the id of its step, the package and the version of the task, and the
values of the parameters. The [workflow](workflow.md) chapter defines the step.

The job has its hash: the hash of the provenance that its new nodes state. The engine
creates no job while an applied job with this hash exists, see [run](run.md).

The job has two more ids: the id of its run, and an id of its own. Each id is a UUID. The
engine receives the id of the run, and creates the id of the job when it creates the job.
When a later run creates the same job again, the job gets a new id. The two ids state
which run and which job created a node, and no part of the framework compares them.
See principle 9 of the [overview](README.md).

The engine fills no default value of a parameter. The job holds the values as the
workflow writes them, and the task uses its own default for a value that the job does
not hold. A template of an output reads only a parameter that the schema requires. So
the workflow always writes each value that a template reads, see [output](output.md).

A workflow that writes a default and a workflow that leaves the default out have two
different jobs, with two different provenances. So a program that writes a workflow
must write the defaults in the same way each time.

The engine refuses the job in five cases:

- the task definition is not for the OME-Zarr version of the dataset,
- the job has a record for a name that is not a node argument,
- a node argument that takes one node has two or more records,
- a record is not what the node argument accepts: it has another type, or a predicate
  does not hold,
- the values of the parameters do not follow the schema of the task definition.

The plan names each refused candidate with its reason, and a plan needs no run. So a user
can see a wrong value before a run starts. For a wrong value, the reason is the message
of the schema.

A node argument that is not optional can have no record. Then the engine does not create
the job, and the candidate is a blocked candidate. See [selection](selection.md).

The job holds three kinds of data for each node, and not the record: the node reference,
the hash and, for an auxiliary node, the value. The harness writes the hashes in the
provenance and the value in the task input, so the harness reads no record. The job
also names the exact outputs of the task in `exact`. The harness writes no path key for
a node of an exact output, see [node](node.md). The job holds the node of
the primary node argument apart from the nodes of the secondary node arguments, as the
task definition does. An optional node argument without a node is empty in the job. A
node argument that takes many nodes has a list in the job.

### The task input

The harness and the task are two processes. They exchange JSON documents and nothing
else, so a task can be in any language.

For one job, the harness does two steps:

1. The harness writes the task input, a JSON document, in a file.
2. The harness runs the command of the task with two more arguments: the file of the
   task input, and the file where the task must write its task output.

```
describe  <file of the task input>  <file of the task output>
```

The task input holds a resolved node reference for each node argument, and the values of
the parameters. The primary node argument and the secondary node arguments are apart, as
in the job. A node reference is relative to the dataset. The harness joins the folder
of the dataset and the node reference, because the harness runs every task. A resolved
node reference is a node reference with two more fields: the folder of the dataset, and
the two joined.

```json
{
  "primary": {
    "name": "image",
    "node": {
      "path": "plate.zarr/A/1/0",
      "id": null,
      "dataset_folder": "/data/screen",
      "absolute_path": "/data/screen/plate.zarr/A/1/0"
    }
  },
  "secondary": {"well": null},
  "parameters": {"word": "picture"}
}
```

A node argument that takes many nodes has a list of resolved node references. The task
opens `absolute_path`, and joins nothing. The task can also read `path`, which is
still relative to the dataset. An optional node argument without a node is `null`. The
resolved node reference of an auxiliary node also holds the value of the node, in
`value`. See [changeset](changeset.md).

The task input is the same in 0.5 and in 1.x, and does not hold the OME-Zarr version. A
task always opens an input, and the document of the input states its version. So the
task reads the version there, and writes each new node in that version. A scan task
takes no node, and reads the version in the document of the dataset, see
[scan](scan.md).

A task that ends with an error fails its job. The harness returns the error text of the
failed job: the end of the error output of the command. A task that fails writes no
task output, so the error text has no other source. For a job that the harness refuses,
the error text is the reason of the harness. The harness prints the error text last on
its own error output, and the runner returns it to the loop, see [runner](runner.md).

The contract of a task is the command and the two documents. A developer can run a task
with no framework: write a task input directly on disk and run the command.

### The contract of a task

A task is the code of a task developer, and the harness runs the code as it is. The
framework cannot stop a task that changes or deletes a file. So the framework states a
contract, checks what is cheap to check, and promises nothing for a task that breaks
the contract.

A task must follow eleven rules:

- create at least one node,
- create the node of each exact output, with the name and at the folder that the output
  states,
- create only nodes that an output declares, when the task definition says
  `"other_outputs": false`,
- create nodes only, and not change or delete a node that exists,
- write at no folder where another job of the same step writes,
- write each new node in the OME-Zarr version of its input, in the folder that the rule
  of the version names,
- replace the data that it finds at the folder of a new node, when no list names the
  node,
- write one changeset for each new node, and no changeset for another node,
- write each path of a changeset relative to the dataset, and inside the dataset,
- write no node in the folder `fractal` of the dataset,
- write nothing else in the dataset.

A scan task follows other rules for the first and the fourth point: it can return no
node, and it returns a node that exists. See [scan](scan.md).

A task can find data at the folder of a new node. Then the task reads the list of the
node that the new node goes inside. The [apply](apply.md) chapter says where the list is
in each OME-Zarr version.

- **The list does not name the new node.** A job that stopped in the middle left the
  data, and no document names it. The task replaces the data.
- **The list names the new node.** The node exists, and another job created it. The task
  ends with an error and changes nothing.

Only the apply writes a node in a list, and the delete removes a node from its list
before its folder. So a list names every node that exists, and names no data that a job
left. No list changes while a job runs.

The jobs of one step run at the same time and read the same lists. So one job cannot
see the new node of another job. When two jobs put a new node inside the same node, the
name of each folder must come from the primary node of its job. For example, the label
of the image `0` in the well `plate/A1` is `plate/A1/0_nuclei.zarr`.

The folder `fractal` of the dataset holds the files of Fractal, for example the ledger.
See [ledger](ledger.md).

The harness and the apply check a task in six ways. The [changeset](changeset.md) and
[apply](apply.md) chapters describe each check.

- The task output follows its schema.
- Each new node is on disk.
- The collection of each new node has a node record.
- Each new node has no node record yet.
- Each new node is in the OME-Zarr version of the dataset, in the folder that the version
  names.
- No two jobs name the same folder for a new node.

These checks find mistakes, and do not find every broken contract. When a task breaks
the contract, the dataset can be wrong, and the framework can fail to see it.

### OME-Zarr 0.5

The type of a 0.5 node is its role, so a node argument accepts a `plate`, a `well`, an
`image`, a `label` or a `table`. Only a node argument whose node is the dataset accepts
a `collection`. The
primary node argument of `segment` is writable, because a 0.5 label goes inside its
image.

```json
{
  "name": "segment",
  "command": "segment",
  "ome_zarr_version": "0.5",
  "primary": {"name": "image", "accepts": {"type": "image", "role": "image"},
              "writable": true},
  "parameters": {"type": "object", "required": ["label_name"],
                 "properties": {"label_name": {"type": "string"},
                                "threshold": {"type": "number"}}},
  "outputs": {
    "label": {"promise": "exact", "type": "label", "role": "label", "in": "image",
              "name": "{label_name}", "path": "labels/{label_name}"}
  },
  "other_outputs": false
}
```python
TaskDefinition(
    name="describe",
    command="describe",
    ome_zarr_version="0.5",
    primary=PrimaryArgument(name="image", accepts=Accepts(type="image")),
    secondary={
        "well": SecondaryArgument(accepts=Accepts(type="well"), optional=True),
    },
    parameters={"type": "object", "properties": {"word": {"type": "string"}}},
)
```

### OME-Zarr 1.x

A node argument accepts a `collection`, a `multiscale` or a custom type. A 1.x node
reference can name an inlined node, with the id of the node.

## Examples

[`mock/examples/task_05.py`](../mock/examples/task_05.py) and
[`mock/examples/task_1x.py`](../mock/examples/task_1x.py), one script for each
OME-Zarr version.

```
uv run python -m mock.examples.task_05
uv run python -m mock.examples.task_1x
```
