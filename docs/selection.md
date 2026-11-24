# Selection

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/selection/common.py) | every version and the server | `Selection`, `DatasetSelection`, `FromSelection` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version. A selection is a part of a step, so
the schema of the workflow holds it. The step, `Step`, is a shape of the
[workflow](workflow.md) chapter.

## Purpose

A task takes nodes as input. The user does not give each node by hand: a step says where
its nodes come from, and the engine finds them. This chapter defines the selection: how a
step finds the node of one node argument.

## Mechanism

### One selection for each node argument

A step has one selection for its primary node argument, and one for each secondary node
argument, by name.

- The primary selection is required, because the primary node argument is never
  optional. The engine makes one job for each node that the primary selection gives.
- An optional secondary node argument can have no selection. Then it gets no node.

The engine resolves a selection from the node records. It opens no file.

### The two forms

A selection has one of two forms. The field `type` names the form.

- **`dataset`**: the dataset itself. The dataset is one node, so a step with this
  primary selection has one job. A converter has this primary selection.
- **`from`**: the nodes that one or more steps made. The selection holds the ids of the
  steps. A node belongs to a step when its provenance names the step. With several
  steps, the selection gives the nodes of all of them.

These are the two steps of the example of the [workflow](workflow.md) chapter:

```json
{
  "id": "convert",
  "name": "Convert the plate",
  "task": {"package": "example-tasks", "name": "convert", "version": "1.0.0"},
  "parameters": {"source": "/raw/screen"},
  "primary": {"type": "dataset"}
}
```

```json
{
  "id": "segment",
  "name": "Segment the nuclei",
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "parameters": {"label_name": "nuclei"},
  "primary": {"type": "from", "steps": ["convert"]}
}
```

The second selection gives every node that the step `convert` made: the plate, the well
and the image. A selection cannot yet give only the images.

### The order of the steps

A `from` selection names only earlier steps of the workflow. The workflow model refuses
three things:

- an id that no step has,
- the id of the step itself,
- the id of a later step.

So a step depends on another step when one of its selections names that step.

## Witness

The examples of this chapter are witnesses. A test checks them against the `Step` model.

```
uv run pytest tests/test_documents.py
```
