# Task

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `TaskDefinition`, `PrimaryArgument`, `SecondaryArgument`, `Accepts`, `Default`, `Resources` | [`task-definition`](../schemas/task-definition.schema.json) |
| | | `Job`, `PrimaryNode`, `JobNode`, `TaskRef` | [`job`](../schemas/job.schema.json) |
| | | `TaskInput`, `ResolvedPrimaryNode` | [`task-input`](../schemas/task-input.schema.json) |

The [resolved node reference](glossary.md#resolved-node-reference), `ResolvedNodeRef`, is a shape of the [node](node.md)
[chapter](glossary.md#chapter).

The shapes are the same for every OME-Zarr version. A [task definition](glossary.md#task-definition) is for one
version.

## Purpose

A [task](glossary.md#task) developer writes a task that takes [nodes](glossary.md#node) and [parameters](glossary.md#parameter) as input (T1). The
developer needs a small interface: what to declare about the task, and what the task
receives when it runs.

This [chapter](glossary.md#chapter) defines the [task definition](glossary.md#task-definition) and the [job](glossary.md#job). The task definition is what a
[task package](glossary.md#task-package) declares about one task, for one OME-Zarr version. The job is what the
[engine](glossary.md#engine) creates for one execution of a task.

Three readers use this chapter. The implementer of the engine creates the job. The
implementer of the [harness](glossary.md#harness) writes the [task input](glossary.md#task-input) and runs the task. A task developer
follows the task input and the [contract](glossary.md#contract) of a task.

This chapter covers the input of a task only. The [changeset](changeset.md) chapter
defines what a task returns. Four pages are parts of this chapter: the
[output](output.md), the [scan](scan.md), the [converter](converter.md) and the
[task package](task-package.md).

## Mechanism

### The task definition

A [task](glossary.md#task) is a command-line program. The [command](glossary.md#command) is the line that starts the task. Each
[node](glossary.md#node) that the task takes is a [node argument](glossary.md#node-argument) with a name. Each other value that the task
takes is a [parameter](glossary.md#parameter). The parameters of a task are one JSON object.

The [task definition](glossary.md#task-definition) declares nine facts:

- the name of the task,
- the command that [runs](glossary.md#run) the task,
- the OME-Zarr version that the task definition is for,
- the [primary node argument](glossary.md#primary-node-argument): its name, what it accepts, and if it is [writable](glossary.md#writable),
- each [secondary node argument](glossary.md#secondary-node-argument): what it accepts, if it is optional, if it takes many
  nodes, if it is writable, and its [default node](glossary.md#default-node),
- the parameters, as one JSON Schema,
- each [output](glossary.md#output) of the task, see [output](output.md),
- if the task can create a node that no output declares,
- texts for a [user](glossary.md#user), and the resources of one [job](glossary.md#job).

A node argument accepts one node type, and can name one [role](glossary.md#role). It can also hold
[predicates](glossary.md#predicate) on the [node record](glossary.md#node-record), with the forms of a [selection](selection.md). The task
developer says what an input is, and not where it comes from (T5). In [1.x](glossary.md#1x) an image and
a label are both a `multiscale`, and the role tells them apart:

```python
Accepts(type="multiscale", role="label")
```

A task has exactly one primary node argument, the unit of work of the task: a [step](glossary.md#step)
runs one job for each node of the primary node argument. The primary node argument is
never optional, so a task always has an input. Every other node argument is a secondary
node argument.

A secondary node argument takes one node. With `many`, it takes many nodes, for example
every table of a plate. Then a job has a list of nodes, in the order of their paths, and then of
their ids. The list is empty only when the node argument is optional.

A writable node argument is a node argument whose node can get a new node inside. Each
output names the writable node argument that its node goes inside. The primary node
argument can be writable: in 0.5 a label goes inside its image.

A secondary node argument that takes one node can have a default node. The default
node is one [relation](glossary.md#relation) in the tree, from the primary node:

- `same_as`: the primary node,
- `parent_of`: the [parent](glossary.md#parent) of the primary node,
- `ancestor_of` with a role: the nearest ancestor of the primary node that has the role.

A step can bind another node to the node argument. When the step binds no node and
the default finds none, the node argument has no node.

A task definition can hold a `description` of the task, of each node argument and of
each output, and a longer text in `docs_info`. The texts are for a user. The
`resources` are the number of CPUs, the memory in megabytes, and if one job needs a
GPU. The resources are for the [runner](glossary.md#runner).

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
```

### The job

A [job](glossary.md#job) is one execution of a [task](glossary.md#task). The job names the task and its [command](glossary.md#command), the OME-Zarr
version, the folder of the [dataset](glossary.md#dataset), one [node](glossary.md#node) for each [node argument](glossary.md#node-argument), and the values of
the [parameters](glossary.md#parameter). The version in the job is for the [harness](glossary.md#harness). The task reads the version
from its input, see "The [task input](glossary.md#task-input)".

The [engine](glossary.md#engine) creates a job from three sources: the [task definition](glossary.md#task-definition) for the OME-Zarr version
of the dataset, the [dataset record](glossary.md#dataset-record), and one [node record](glossary.md#node-record) for each node argument. The job
takes the folder and the OME-Zarr version from the dataset record. The engine reads the
type of each node from its node record and not from the disk, so the engine opens no
file.

The job also has the id of its [step](glossary.md#step), the package and the version of the task, and the
values of the parameters. The [workflow](workflow.md) [chapter](glossary.md#chapter) defines the step.

The job has its [hash](glossary.md#hash): the hash of the [provenance](glossary.md#provenance) that its new nodes state. The engine
creates no job while an [applied job](glossary.md#applied-job) with this hash exists, see [run](run.md).

The job has two more ids: the id of its [run](glossary.md#run), and an id of its own. Each id is a [UUID](glossary.md#uuid). The
engine receives the id of the run, and creates the id of the job when it creates the job.
When a later run creates the same job again, the job gets a new id. The two ids state
which run and which job created a node, and no part of the [framework](glossary.md#framework) compares them.
See principle 9 of the [overview](README.md).

The engine fills no default value of a parameter. The job holds the values as the
[workflow](glossary.md#workflow) writes them, except a value that the predictor fills as a template, see
[output](output.md). The task uses its own default for a value that the job does
not hold. A [template](glossary.md#template) of an [output](glossary.md#output) reads only a parameter that the schema requires. So
the workflow always writes each value that a template reads, see [output](output.md).

A workflow that writes a default and a workflow that leaves the default out have two
different jobs, with two different provenances. So a program that writes a workflow
must write the defaults in the same way each time.

The engine refuses the job in five cases:

- the task definition is not for the OME-Zarr version of the dataset,
- the job has a record for a name that is not a node argument,
- a node argument that takes one node has two or more records,
- a [record](glossary.md#record) is not what the node argument accepts: it has another type, or a [predicate](glossary.md#predicate)
  does not hold,
- the values of the parameters do not follow the schema of the task definition.

The [plan](glossary.md#plan) names each [refused candidate](glossary.md#refused-candidate) with its reason, and so does the
preview. So a [user](glossary.md#user) can see a wrong value before a run starts. For a wrong value, the reason is the message
of the schema.

A node argument that is not optional can have no record. Then the engine does not create
the job, and the [candidate](glossary.md#candidate) is a [blocked candidate](glossary.md#blocked-candidate). See [selection](selection.md).

The job holds three kinds of data for each node, and not the record: the [node reference](glossary.md#node-reference),
the hash and, for an [auxiliary node](glossary.md#auxiliary-node), the value. The harness writes the hashes in the
provenance and the value in the task input, so the harness reads no record. The job
also names the [exact outputs](glossary.md#exact-output) of the task in `exact`. The harness writes no [path key](glossary.md#path-key) for
a node of an exact output, see [node](node.md). The job holds the node of
the [primary node argument](glossary.md#primary-node-argument) apart from the nodes of the [secondary node arguments](glossary.md#secondary-node-argument), as the
task definition does. An optional node argument without a node is empty in the job. A
node argument that takes many nodes has a list in the job.

### The task input

The [harness](glossary.md#harness) and the [task](glossary.md#task) are two processes. They exchange JSON [documents](glossary.md#document) and nothing
else, so a task can be in any language.

For one [job](glossary.md#job), the harness does two steps:

1. The harness writes the [task input](glossary.md#task-input), a JSON document, in a file.
2. The harness runs the [command](glossary.md#command) of the task with two more arguments: the file of the
   task input, and the file where the task must write its [task output](glossary.md#task-output).

```
describe  <file of the task input>  <file of the task output>
```

The task input holds a [resolved node reference](glossary.md#resolved-node-reference) for each [node argument](glossary.md#node-argument), and the values of
the [parameters](glossary.md#parameter). The [primary node argument](glossary.md#primary-node-argument) and the [secondary node arguments](glossary.md#secondary-node-argument) are apart, as
in the job. A [node reference](glossary.md#node-reference) is relative to the [dataset](glossary.md#dataset). The harness joins the folder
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

A node argument that takes many [nodes](glossary.md#node) has a list of resolved node references. The task
opens `absolute_path`, and joins nothing. The task can also read `path`, which is
still relative to the dataset. An optional node argument without a node is `null`. The
resolved node reference of an [auxiliary node](glossary.md#auxiliary-node) also holds the value of the node, in
`value`. See [changeset](changeset.md).

The task input is the same in 0.5 and in [1.x](glossary.md#1x), and does not hold the OME-Zarr version. A
task always opens an input, and the document of the input states its version. So the
task reads the version there, and writes each new node in that version. A [scan task](glossary.md#scan-task)
takes no node, and reads the version in the document of the dataset, see
[scan](scan.md).

A task ends with an error when the exit status of its command is not zero. A task that
ends with an error fails its job. With the exit status zero, the harness reads the task
output, and refuses the job when the file is absent or does not follow its schema. The harness returns the [error text](glossary.md#error-text) of the
[failed job](glossary.md#failed-job): the end of the error output of the command. A task that fails writes no
task output, so the error text has no other source. For a job that the harness refuses,
the error text is the reason of the harness. The harness prints the error text last on
its own error output, and the [runner](glossary.md#runner) returns it to the [loop](glossary.md#loop), see [runner](runner.md).

The [contract](glossary.md#contract) of a task is the command and the two documents. A developer can run a task
with no [framework](glossary.md#framework): write a task input directly on disk and run the command.

### The contract of a task

A [task](glossary.md#task) is the code of a task developer, and the [harness](glossary.md#harness) runs the code as it is. The
[framework](glossary.md#framework) cannot stop a task that changes or deletes a file. So the framework states a
[contract](glossary.md#contract), checks what is cheap to check, and promises nothing for a task that breaks
the contract.

A task must follow twelve rules:

- create the [node](glossary.md#node) of each [exact output](glossary.md#exact-output), with the name and at the folder that the [output](glossary.md#output)
  states,
- create only nodes that an output declares, when the [task definition](glossary.md#task-definition) says
  `"other_outputs": false`,
- create nodes only, and not change or delete a node that exists,
- write at no folder where another [job](glossary.md#job) of the same [step](glossary.md#step) writes,
- write each new node in the OME-Zarr version of its input, in the folder that the rule
  of the version names,
- replace the data that it finds at the folder of a new node, when no [list](glossary.md#list) names the
  node,
- write one [changeset](glossary.md#changeset) for each new node, and no changeset for another node,
- write each path of a changeset relative to the [dataset](glossary.md#dataset), and inside the dataset,
- write no node in the folder `fractal` of the dataset,
- write the name of each new 1.x node in its document, as in its changeset,
- write nothing else in the dataset,
- read the [data of a node](glossary.md#data-of-a-node) only when the task input names the node.

A [scan task](glossary.md#scan-task) follows other rules for the third and the last point. It returns a
node that exists, and it can read the document of the dataset and each node that it
returns. See [scan](scan.md).

The [hash](glossary.md#hash) of a job holds the nodes that the task input names, and no other node. So
a job that reads another node keeps its hash when that node changes, and its nodes stay
[current](glossary.md#current-node). The framework does not check the last rule. A node inside a named node is
another node, for example a 0.5 label inside its image.

A task can find data at the folder of a new node. Then the task reads the list of the
node that the new node goes inside. The [apply](apply.md) [chapter](glossary.md#chapter) says where the list is
in each OME-Zarr version.

- **The list does not name the new node.** A job that stopped in the middle left the
  data, and no [document](glossary.md#document) names it. The task replaces the data.
- **The list names the new node.** The node exists, and another job created it. The task
  ends with an error and changes nothing.

The apply writes the new node of a job in a list only after the job ended. So this
check does not find a job that still runs, or a job that waits for its apply. The apply
finds two jobs that name one folder, see [apply](apply.md).

Only the [apply](glossary.md#apply) writes a node in a list, and the [delete](glossary.md#delete) removes a node from its list
before its folder. So a list names every node that exists, and names no data that a job
left.

While a job runs, an apply can add the node of another job to a list. The delete and
the [clear](glossary.md#clear) wait for each job that runs, so no node leaves a list while a job runs.
The apply replaces the [document](glossary.md#document) of a list. A task that reads the document at that
time can get an error of the file system. Then the task reads the document again.

The jobs of one step run at the same time. A list names the new node of a job only
after the apply of that job. So a job cannot know which new nodes of other jobs a list
names. When two jobs put a new node inside the same node, the
name of each folder must come from the primary node of its job. For example, the label
of the image `0` in the well `plate/A1` is `plate/A1/0_nuclei.zarr`.

The folder `fractal` of the dataset holds the files of Fractal, for example the [ledger](glossary.md#ledger).
See [ledger](ledger.md).

The harness and the apply check a task in six ways. The [changeset](changeset.md) and
[apply](apply.md) chapters describe each check.

- The [task output](glossary.md#task-output) follows its schema.
- Each new node is on disk.
- The [parent](glossary.md#parent) of each new node has a [node record](glossary.md#node-record).
- Each new node has no node record yet.
- Each new node is in the OME-Zarr version of the dataset, in the folder that the version
  names.
- No two jobs name the same folder for a new node.

These checks find mistakes, and do not find every broken contract. When a task breaks
the contract, the dataset can be wrong, and the framework can fail to see it.

### OME-Zarr 0.5

The type of a 0.5 [node](glossary.md#node) is its [role](glossary.md#role), so a [node argument](glossary.md#node-argument) accepts a `plate`, a `well`, an
`image`, a `label` or a `table`. Only a node argument whose node is the [dataset](glossary.md#dataset) accepts
a `collection`. The
[primary node argument](glossary.md#primary-node-argument) of `segment` is [writable](glossary.md#writable), because a 0.5 label goes inside its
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
```

### OME-Zarr 1.x

A [node argument](glossary.md#node-argument) accepts a `collection`, a `multiscale` or a custom type. A [1.x](glossary.md#1x) [node
reference](glossary.md#node-reference) can name an [inlined node](glossary.md#inlined-node), with the id of the [node](glossary.md#node).

## Examples

[`mock/examples/task_05.py`](../mock/examples/task_05.py) and
[`mock/examples/task_1x.py`](../mock/examples/task_1x.py), one script for each
OME-Zarr version.

```
uv run python -m mock.examples.task_05
uv run python -m mock.examples.task_1x
```
