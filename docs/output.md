# The output

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `ExactOutput`, `MaybeOutput` | [`task-definition`](../schemas/task-definition.schema.json) |
| | | `PredictRequest`, `PredictTask`, `KnownNode` | [`predict-request`](../schemas/predict-request.schema.json) |
| | | `Prediction`, `PredictedNode` | [`prediction`](../schemas/prediction.schema.json) |
| | | `PredictRefusal` | [`predict-refusal`](../schemas/predict-refusal.schema.json) |

This page is a part of the [task](task.md) chapter. The task definition,
`TaskDefinition`, is a shape of that chapter.

## Purpose

A user wants to see what a run creates before the run starts (U1). The engine wants to
create a later job before an earlier job ended. Both need the nodes of a job before the
job runs. A task developer can state these nodes for most tasks, and for some tasks only
the data decides them.

This page defines the output, the template and the predictor. A task developer writes
the outputs of a task. The implementer of the engine, of the server or of a user
interface uses the predictor.

## Mechanism

### What a task definition says about its nodes

A task definition says what the task creates in three ways. A task can use the three
together.

| what the task definition holds | what the task says | what is known before the job runs |
| --- | --- | --- |
| an exact output | "I create exactly this node." | the type, the role, the name, the path and the hash of the node |
| a maybe output | "I can create nodes of this type and role: none, one or many." | the type and the role |
| `"other_outputs": true` | "I can create nodes that I do not declare." | nothing |

`outputs` holds the exact outputs and the maybe outputs, by name. The field `promise` of
an output is `exact` or `maybe`. The task definition always writes `other_outputs`, as
`true` or `false`.

Each node holds the name of its output. A [selection](selection.md) can name the nodes
of one output of a step.

### The exact output

An exact output is one node. It states the type and the role of the node, and three
more fields:

- `in`: the name of a writable node argument. The node goes inside the node of this node
  argument.
- `name`: the name of the node, a template.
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

For the image `0` in the well `plate/A1` and the parameter `"label_name": "nuclei"`,
the node has the name `0_nuclei` and the path `plate/A1/0_nuclei.zarr`.

### The maybe output

A maybe output states a type, a role and `in`, and no name and no path. The task gives
the name and the path of each node when it runs, in the [changeset](changeset.md) of
the node. A node of a maybe output can go inside the node of `in`, or inside another
new node of the same job.

```json
{"promise": "maybe", "type": "multiscale", "role": "image", "in": "container"}
```

An output that exists only for some values of a parameter is a maybe output.

### The template

A template is a text with names in braces. The predictor replaces each name with its
value. A template can read two kinds of name:

- `<node argument>.name`: the name of the node of a node argument. The node argument
  takes one node and is not optional.
- a parameter that the JSON Schema of the task requires, as a string or an integer.

A template has no nesting, no filter and no literal brace. A filled `path` is a relative
path below the node of `in`.

A step can write a template as the value of a parameter, when a template of an output
reads that parameter. Such a value reads only names of the first kind. For example, a
step writes `"label_name": "{image.name}_nuclei"`. The predictor fills the value of
the parameter first, and then the templates of the output. The job and the provenance
hold the filled value. The predictor fills no other parameter, so a parameter that no
template reads can hold a brace.

### The foreign node, the auxiliary node and the hash

An output can have three more marks.

- **`"foreign": true`.** The task does not write the data of the node. A person or
  another program writes the data, and the job fails until the data is there. See
  [converter](converter.md) for the import.
- **`"type": "auxiliary"`.** The node is an auxiliary node, a small JSON value with no
  folder. An exact output of this type has no `path`. See [changeset](changeset.md).
- **`"hash_from": "node"`.** The hash of the node comes from the node itself, and not
  from the job. Only a task whose primary node is the dataset can use this mark, and
  the engine refuses a job of such a task on another node. See [node](node.md) and
  [converter](converter.md).

### The predictor

The predictor is a component of the framework. The predictor says what a job creates,
before the job runs. The engine, the server and a user interface use the same
predictor, so they agree on each name, each path and each hash.

The predictor is a command with two arguments: the file of the predict request, and the
file where the predictor writes its answer. The predictor opens no other file and
reads no database.

```
predict  <file of the predict request>  <file of the answer>
```

The predict request holds the task definition with its package and its version, the
values of the parameters as the step writes them, the primary node, and the nodes
above the primary node. It also holds each node that the step binds to a secondary node
argument.

```json
{
  "task": {
    "package": "example-tasks",
    "version": "1.0.0",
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
    }
  },
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "primary": {
    "path": "plate/A1/0.zarr", "type": "multiscale", "name": "0", "role": "image",
    "hash": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
  },
  "ancestors": [
    {"path": "plate/A1", "type": "collection", "name": "A1", "role": "well",
     "hash": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"}
  ]
}
```

The prediction holds five kinds of data:

- the values of the parameters, with each template filled,
- the node of each secondary node argument: the node that the step binds, or the
  default node,
- the hash of the job,
- the node of each exact output, with its name, its path and its hash,
- the names of the maybe outputs, and the names that a template of the task can read.

```json
{
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "secondary": {"container": {"path": "plate/A1"}},
  "job": "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
  "outputs": {
    "label": {
      "type": "multiscale", "role": "label", "name": "0_nuclei",
      "path": "plate/A1/0_nuclei.zarr",
      "inside": {"path": "plate/A1"},
      "hash": "c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708"
    }
  },
  "maybe": [],
  "readable": ["image.name", "container.name", "label_name"]
}
```

A user interface shows the names of `readable` when a user writes the value of a
parameter. The hashes follow the rules of the [node](node.md) chapter, and this job is
the example of that chapter.

When the predictor cannot predict the job, it returns a refusal with the reason, for
example a parameter that a template reads and the step does not write.

```json
{"refused": "the template of the output label reads label_name, and the step does not write it"}
```

## Witness

The examples of this page are the witness. A test checks each example against its
model, and computes the two hashes of the prediction again from the predict request.

```
uv run pytest tests/test_documents.py
```
