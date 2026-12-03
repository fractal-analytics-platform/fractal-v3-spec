# The output

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `ExactOutput`, `MaybeOutput` | [`task-definition`](../schemas/task-definition.schema.json) |
| | | `PredictRequest`, `KnownPrimaryNode`, `KnownNode` | [`predict-request`](../schemas/predict-request.schema.json) |
| | | `Prediction`, `PredictedNode` | [`prediction`](../schemas/prediction.schema.json) |
| | | `PredictRefusal` | [`predict-refusal`](../schemas/predict-refusal.schema.json) |

This page is a part of the [task](task.md) [chapter](glossary.md#chapter). The [task definition](glossary.md#task-definition),
`TaskDefinition`, is a shape of that chapter.

## Purpose

A [user](glossary.md#user) wants to see what a [run](glossary.md#run) creates before the run starts (U1). The [engine](glossary.md#engine) wants to
create a later [job](glossary.md#job) before an earlier job ended. Both need the [nodes](glossary.md#node) of a job before the
job runs. A [task](glossary.md#task) developer can state these nodes for most tasks, and for some tasks only
the data decides them.

This page defines the [output](glossary.md#output), the [template](glossary.md#template) and the [predictor](glossary.md#predictor). A task developer writes
the outputs of a task. The implementer of the engine, of the [server](glossary.md#server) or of a user
interface uses the predictor.

## Mechanism

### What a task definition says about its nodes

A [task definition](glossary.md#task-definition) says what the [task](glossary.md#task) creates in three ways. A task can use the three
together.

| what the task definition holds | what the task says | what is known before the job runs |
| --- | --- | --- |
| an [exact output](glossary.md#exact-output) | "I create exactly this [node](glossary.md#node)." | the type, the [role](glossary.md#role), the name, the path and the [hash](glossary.md#hash) of the node |
| a [maybe output](glossary.md#maybe-output) | "I can create nodes of this type and role: none, one or many." | the type and the role |
| `"other_outputs": true` | "I can create nodes that I do not declare." | nothing |

`outputs` holds the exact outputs and the maybe outputs, by name. The field `promise` of
an [output](glossary.md#output) is `exact` or `maybe`. The task definition always writes `other_outputs`, as
`true` or `false`.

Each node holds the name of its output. A [selection](selection.md) can name the nodes
of one output of a [step](glossary.md#step).

### The exact output

An [exact output](glossary.md#exact-output) is one [node](glossary.md#node). It states the type and the [role](glossary.md#role) of the node, and three
more fields:

- `in`: the name of a [writable](glossary.md#writable) [node argument](glossary.md#node-argument). The node goes inside the node of this node
  argument.
- `name`: the name of the node, a [template](glossary.md#template).
- `path`: the folder of the node, relative to the node of `in`, a template.

```json
{
  "promise": "exact",
  "type": "multiscale",
  "role": "label",
  "in": "container",
  "name": "{image.name}_{label_name}",
  "path": "{image.name}_{label_name}.zarr"
}
```

For the image `0` in the well `plate/A1` and the [parameter](glossary.md#parameter) `"label_name": "nuclei"`,
the node has the name `0_nuclei` and the path `plate/A1/0_nuclei.zarr`.

### The maybe output

A [maybe output](glossary.md#maybe-output) states a type, a [role](glossary.md#role) and `in`, and no name and no path. The [task](glossary.md#task) gives
the name and the path of each [node](glossary.md#node) when it runs, in the [changeset](changeset.md) of
the node. A node of a maybe output can go inside the node of `in`, or inside another
new node of the same [job](glossary.md#job).

```json
{"promise": "maybe", "type": "multiscale", "role": "image", "in": "container"}
```

An [output](glossary.md#output) that exists only for some values of a [parameter](glossary.md#parameter) is a maybe output.

### The template

A [template](glossary.md#template) is a text with names in braces. The [predictor](glossary.md#predictor) replaces each name with its
value. A template can read two kinds of name:

- `<node argument>.name`: the name of the [node](glossary.md#node) of a [node argument](glossary.md#node-argument). The node argument
  takes one node and is not optional.
- a [parameter](glossary.md#parameter) that the JSON Schema of the [task](glossary.md#task) requires, as a string or an integer.

A template has no nesting, no filter and no literal brace. A filled `path` is a relative
path below the node of `in`. The path of the new node is the folder of the node of `in`,
a `/` and the filled `path`, for example `plate/A1` and `0_nuclei.zarr`. The predictor refuses a filled `name` or `path`
that is empty, and a filled `path` that starts with `/` or holds `..`.

A [step](glossary.md#step) can write a template as the value of a parameter, when a template of an [output](glossary.md#output)
reads that parameter. Such a value reads only names of the first kind. For example, a
step writes `"label_name": "{image.name}_nuclei"`. The predictor fills the value of
the parameter first, and then the templates of the output. The [job](glossary.md#job) and the [provenance](glossary.md#provenance)
hold the filled value. The predictor fills no other parameter, so a parameter that no
template reads can hold a brace.

### The foreign node and the auxiliary node

An [output](glossary.md#output) can have two more marks.

- **`"foreign": true`.** The [task](glossary.md#task) does not write the data of the [node](glossary.md#node). A person or
  another program writes the data, and the [job](glossary.md#job) fails until the data is there.
- **`"type": "auxiliary"`.** The node is an [auxiliary node](glossary.md#auxiliary-node), a small JSON value with no
  folder. An [exact output](glossary.md#exact-output) of this type has no `path`. See [changeset](changeset.md).

### The outputs of a scan task

A [scan task](glossary.md#scan-task) has [exact outputs](glossary.md#exact-output) and [maybe outputs](glossary.md#maybe-output) too, with the same two marks. An
[output](glossary.md#output) of a scan task has no `in`, and the [hash](glossary.md#hash) of its [node](glossary.md#node) comes from the node and
not from a [job](glossary.md#job). See [scan](scan.md).

### The predictor

The [predictor](glossary.md#predictor) is a [component](glossary.md#component) of the [framework](glossary.md#framework). The predictor says what a [job](glossary.md#job) creates,
before the job runs. The [engine](glossary.md#engine), the [server](glossary.md#server) and a user interface use the same
predictor, so they agree on each name, each path and each [hash](glossary.md#hash).

The predictor is a command with two arguments: the file of the [predict request](glossary.md#predict-request), and the
file where the predictor writes its answer. The predictor opens no other file and
reads no [database](glossary.md#database).

```
predict  <file of the predict request>  <file of the answer>
```

The predict request holds the [task](glossary.md#task) as the [step](glossary.md#step) names it, its [task definition](glossary.md#task-definition), the
values of the [parameters](glossary.md#parameter) as the step writes them, the primary [node](glossary.md#node), and the nodes
above the primary node. It also holds each node that the step binds to a [secondary node
argument](glossary.md#secondary-node-argument).

```json
{
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "definition": {
    "name": "segment",
    "command": "segment",
    "ome_zarr_version": "1.0",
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
  },
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "primary": {
    "name": "image",
    "node": {
      "path": "plate/A1/0.zarr", "type": "multiscale", "name": "0", "role": "image",
      "hash": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
    }
  },
  "ancestors": [
    {"path": "plate/A1", "type": "collection", "name": "A1", "role": "well",
     "hash": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"}
  ]
}
```

The predictor works in five steps, because each step reads the result of the step
before:

1. The predictor finds the node of each secondary node argument: the node that the step
   binds, or the default node.
2. The predictor fills each value of a parameter that is a template.
3. The predictor fills the `name` and the `path` of each exact output.
4. The predictor computes the hash of the job, from the task, the filled values and the
   hash of each node.
5. The predictor computes the hash of the node of each exact output.

The [prediction](glossary.md#prediction) holds five kinds of data:

- the values of the parameters, with each [template](glossary.md#template) filled,
- the node of each secondary node argument: the node that the step binds, or the
  [default node](glossary.md#default-node),
- the hash of the job,
- the node of each [exact output](glossary.md#exact-output), with its name, its path and its hash,
- the names of the [maybe outputs](glossary.md#maybe-output), and the names that a template of the task can read.

```json
{
  "type": "prediction",
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "secondary": {"container": {"path": "plate/A1"}},
  "job_hash": "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
  "outputs": {
    "label": {
      "type": "multiscale", "role": "label", "name": "0_nuclei",
      "path": "plate/A1/0_nuclei.zarr",
      "parent": {"path": "plate/A1"},
      "hash": "c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708"
    }
  },
  "maybe": [],
  "readable": ["image.name", "container.name", "label_name"]
}
```

A user interface shows the names of `readable` when a user writes the value of a
parameter. The hashes follow the rules of the [node](node.md) [chapter](glossary.md#chapter), and this job is
the example of that chapter.

The answer of the predictor has the field `type`: `prediction` or `refusal`. When the
predictor cannot predict the job, it returns a refusal with the reason, for
example a parameter that a template reads and the step does not write.

```json
{"type": "refusal",
 "text": "the template of the output label reads label_name, and the step does not write it"}
```

## Examples

A test checks each example of this page against its model, and computes the two [hashes](glossary.md#hash)
of the [prediction](glossary.md#prediction) again from the [predict request](glossary.md#predict-request).

```
uv run pytest tests/test_documents.py
```
