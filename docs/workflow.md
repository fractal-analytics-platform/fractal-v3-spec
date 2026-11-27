# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step`, `Arm`, `SkipArm`, `WhenNodes`, `WhenPredicates` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version. The job, `Job`, is a shape of the
[task](task.md) chapter. The provenance, `Provenance`, is a shape of the
[changeset](changeset.md) chapter. The selection, `Selection`, is a shape of the
[selection](selection.md) chapter.

## Purpose

A user chains tasks into a workflow, and Fractal runs the workflow on a dataset. This
chapter defines the workflow and the step.

## Mechanism

### The workflow

A workflow is a list of steps. A step can depend on another step: a selection of the step
names the other step. A step comes after every step that it depends on. The order of the
list means nothing else.

The workflow is a JSON document. The engine receives it with the records.

The workflow has no OME-Zarr version. The engine takes the version from the dataset
record.

### The step

A step is exactly one task. A converter is a step like any other. The workflow holds five
things for a step:

- an id,
- a name,
- the task: its task package, its name and the version of the task package,
- the values of the parameters,
- one selection for each node argument. See [selection](selection.md).

A step can also hold arms.

One task can be in two steps, for example a segmentation with two sets of parameters. So
each step has an id.

- The framework creates the id when it creates the step. The id is the name of the task,
  for example `segment`. When another step of the workflow has that id, the framework
  adds a number: `segment-2`.
- The id never changes. The user can change the name, the parameters and the place of the
  step in the list, and the id stays.
- A step that the user removes and adds again gets the same id, when no other step took
  the id.

```json
{
  "steps": [
    {
      "id": "convert",
      "name": "Convert the plate",
      "task": {"package": "example-tasks", "name": "convert", "version": "1.0.0"},
      "parameters": {"source": "/raw/screen"},
      "primary": {"type": "dataset"}
    },
    {
      "id": "segment",
      "name": "Segment the nuclei",
      "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
      "parameters": {"label_name": "nuclei"},
      "primary": {
        "type": "from",
        "steps": ["convert"],
        "where": [{"type": "equals", "attribute": "role", "value": "image"}]
      }
    }
  ]
}
```

### The arms

A step can have an ordered list of arms. An arm gives other values of the parameters to
the jobs of some nodes. For example, the jobs of `segment` fail on two images, and the
user gives a lower threshold to these two images. No other step changes.

An arm has a condition, `when`, on the primary node of the job, and its own
`parameters`. The condition has one of two forms:

- `nodes`: a list of node references. The condition holds when the primary node is one
  of them.
- `where`: a list of predicates, as in a [selection](selection.md). The condition holds
  when every predicate holds for the primary node.

The engine reads the arms in order when it makes a job. The job takes the `parameters`
of the first arm that holds. When no arm holds, the job takes the `parameters` of the
step.

The `parameters` of an arm are a full set of values, as the `parameters` of the step
are. A job of an arm takes no value from the `parameters` of the step, and the engine
merges nothing. The parameters of a task can be nested, and a merge of two nested values
has no clear rule.

A list of node references is only in an arm. It is never a part of a selection.

An arm can give `skip` in place of `parameters`. When the first arm that holds is a
`skip` arm, the engine does not make the job. The job is a skipped job.

- A filter for a part of the dataset is a `skip` arm of a step. The workflow has no
  list of nodes outside the steps.
- A `skip` arm with predicates needs no path, for example for the images of one row.
- A `skip` arm also has a `when`.
- A `skip` arm is for one step. A later step with the same primary nodes needs its own
  `skip` arm.

```json
{
  "id": "segment",
  "name": "Segment the nuclei",
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "primary": {
    "type": "from",
    "steps": ["convert"],
    "where": [{"type": "equals", "attribute": "role", "value": "image"}]
  },
  "arms": [
    {
      "when": {"nodes": [{"path": "plate.zarr/B/3/0"}, {"path": "plate.zarr/C/7/1"}]},
      "parameters": {"label_name": "nuclei", "threshold": 0.2}
    },
    {
      "when": {"where": [{"type": "equals", "attribute": "values.row", "value": "C"}]},
      "parameters": {"label_name": "nuclei", "threshold": 0.3}
    },
    {
      "when": {"where": [{"type": "equals", "attribute": "values.row", "value": "H"}]},
      "skip": true
    }
  ]
}
```

The image `plate.zarr/C/7/1` is in row C, and the first two arms hold for it. The job
takes the `parameters` of the first arm. The step makes no job for the images of row H.

### The step and the provenance

The engine writes the id of the step in each job of the step. The harness copies the id
from the job in the provenance of each new node. So a selection can name the nodes of one
step.

The provenance also holds the task, the values of the parameters and the inputs. So a
reader understands a node without the workflow.

## Witness

The examples of this chapter are witnesses. A test checks them against the `Workflow`
model and the `Step` model.
The witnesses of the [changeset](changeset.md) chapter show the step: the
provenance on the new label names the step of the job. The witnesses of the
[selection](selection.md) chapter show the arms: two arms hold for one image, and the
first arm gives the `parameters`. A `skip` arm holds for another image, and its job is a
skipped job.

```
uv run pytest tests/test_documents.py
uv run python -m mock.witnesses.changeset_05
uv run python -m mock.witnesses.changeset_1x
uv run python -m mock.witnesses.selection_05
uv run python -m mock.witnesses.selection_1x
```
