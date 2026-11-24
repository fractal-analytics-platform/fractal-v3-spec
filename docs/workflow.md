# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step` | [`workflow`](../schemas/workflow.schema.json) |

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

### The step and the provenance

The engine writes the id of the step in each job of the step. The harness copies the id
from the job in the provenance of each new node. So a selection can name the nodes of one
step.

The provenance also holds the task, the values of the parameters and the inputs. So a
reader understands a node without the workflow.

## Witness

The example of this chapter is a witness. A test checks it against the `Workflow` model.
The witnesses of the [changeset](changeset.md) chapter show the step: the
provenance on the new label names the step of the job.

```
uv run pytest tests/test_documents.py
uv run python -m mock.witnesses.changeset_05
uv run python -m mock.witnesses.changeset_1x
```
