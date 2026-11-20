# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version. The job, `Job`, is a shape of the
[task](task.md) chapter. The provenance, `Provenance`, is a shape of the
[changeset](changeset.md) chapter.

## Purpose

A user chains tasks into a workflow, and Fractal runs the workflow on a dataset. This
chapter defines the workflow and the step.

## Mechanism

### The workflow

A workflow is a list of steps. A step can depend on another step: it takes nodes that the
other step made. A step comes after every step that it depends on. The order of the list
means nothing else.

The workflow is a JSON document. The engine receives it with the records. This
specification does not say where the workflow is kept.

The workflow has no OME-Zarr version. The engine takes the version from the dataset
record.

### The step

A step is exactly one task. A converter is a step like any other. The workflow holds four
things for a step:

- an id,
- a name,
- the task: its task package, its name and the version of the task package,
- the values of the parameters.

One task can be in two steps, for example a segmentation with two sets of parameters. So
each step has an id.

- The framework creates the id when it creates the step. The id is a short random string,
  for example `k3f9x2ab`.
- The id never changes. The user can change the name, the parameters and the place of the
  step in the list, and the id stays.

```json
{
  "steps": [
    {
      "id": "p7c2m4qd",
      "name": "Convert the plate",
      "task": {"package": "example-tasks", "name": "convert", "version": "1.0.0"},
      "parameters": {"source": "/raw/screen"}
    },
    {
      "id": "k3f9x2ab",
      "name": "Segment the nuclei",
      "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
      "parameters": {"label_name": "nuclei"}
    }
  ]
}
```

### The step of a node

Each new node names the step that made it.

1. **The job.** The engine writes the id of the step in each job of the step.
2. **The provenance.** The harness copies the id from the job in the provenance of each
   new node. So the disk names the step.

The provenance also holds the task, the values of the parameters and the inputs. So a
reader understands a node without the workflow. The id of the step says only which nodes
one step made.

## Witness

The example of this chapter is a witness. A test checks it against the `Workflow` model.
The witnesses of the [changeset](changeset.md) chapter show the step of a node: the
provenance on the new label names the step of the job.

```
uv run pytest tests/test_documents.py
uv run python -m mock.witnesses.changeset_05
uv run python -m mock.witnesses.changeset_1x
```
