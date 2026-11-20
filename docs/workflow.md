# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version.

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
- No other step gets the id, also after the user removes the step.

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

## Witness

The example of this chapter is the witness. A test checks it against the `Workflow`
model. The chapter has no script in the mock.

```
uv run pytest tests/test_documents.py
```
