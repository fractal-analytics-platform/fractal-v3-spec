# Selection

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/selection/common.py) | every version and the server | `Selection`, `DatasetSelection`, `FromSelection`, `RelatedSelection`, `Exists`, `NotExists`, `Equals`, `NotEquals`, `SiblingOf`, `DescendantOf`, `AncestorOf`, `DerivedFrom` | [`workflow`](../schemas/workflow.schema.json) |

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

### The three forms

A selection has one of three forms. The field `type` names the form.

- **`dataset`**: the dataset itself. The dataset is one node, so a step with this
  primary selection has one job. A converter has this primary selection.
- **`from`**: the nodes that one or more steps made. The selection holds the ids of the
  steps. A node belongs to a step when its provenance names the step. With several
  steps, the selection gives the nodes of all of them.
- **`related`**: the nodes that a walk reaches from a node of the job. Only a secondary
  selection has this form.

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
  "primary": {
    "type": "from",
    "steps": ["convert"],
    "where": [{"type": "equals", "attribute": "role", "value": "image"}]
  }
}
```

### The predicates

The step `convert` made the plate, the well and the image. A `from` selection has a list
of predicates, `where`, that says which of these nodes it gives. Every predicate must
hold for a node. The second example above gives only the images.

A selection can have any number of predicates, also several on one attribute. A predicate
reads one attribute of the node record. It has one of four forms:

| form | holds when |
| --- | --- |
| `exists` | the attribute is present |
| `not_exists` | the attribute is absent |
| `equals` | the attribute has the value |
| `not_equals` | the attribute has another value, or is absent |

A predicate can read four attributes:

- `type`, `name` and `role`. The predicate reads them on the node itself.
- `values.<key>`, a free value of the Fractal trait. The predicate reads it on the node,
  or on the nearest ancestor that has the key.

So a predicate on an image can read a value of its well. This selection gives the images
of row B:

```json
{
  "type": "from",
  "steps": ["convert"],
  "where": [
    {"type": "equals", "attribute": "role", "value": "image"},
    {"type": "equals", "attribute": "values.row", "value": "B"}
  ]
}
```

A predicate reads nothing along the provenance. A label does not get a value of the image
that it was made from. A step of the path of a `related` selection has predicates too.

### The related selection

A primary selection gives many nodes, one for each job. A secondary selection often must
give the one node that belongs to the primary node of the job. A `from` selection cannot
say this, because it does not know the primary node. A `related` selection says it: it is
a walk from a node of the job.

A `related` selection has an anchor and a path.

- The anchor is where the walk starts. With no anchor, the walk starts at the primary
  node of the job. An anchor can also be the name of another secondary node argument of
  the step. Then the engine resolves that argument first, and the walk starts at its
  node.
- The path is a list of steps. Each step maps a set of nodes to a set of nodes.

| step | gives |
| --- | --- |
| `sibling_of` | the other nodes with the same parent |
| `descendant_of` | every node under the node, at every level |
| `ancestor_of` | every node above the node, at every level |
| `derived_from` | the nodes whose provenance has the node as an input, primary or secondary |

Each step has `steps` and can have `where`. They filter the set that the step gives: a
node stays when one of the named steps made it and every predicate holds. The next step
starts from the nodes that stay. The selection gives the nodes that stay after the last
step. Every step of a path names its steps, so a step of the workflow depends only on
steps that its selections name.

This selection gives the label `nuclei` that the step `segment` made from the image of
the job. It is the same in 0.5 and in 1.x, because `derived_from` does not read the
tree:

```json
{
  "type": "related",
  "path": [
    {
      "type": "derived_from",
      "steps": ["segment"],
      "where": [{"type": "equals", "attribute": "name", "value": "nuclei"}]
    }
  ]
}
```

A filter in the middle of a path says which node the walk goes through. This selection
gives the table that the step `measure` made from the image with acquisition 0 in the
well of the job:

```json
{
  "type": "related",
  "path": [
    {
      "type": "sibling_of",
      "steps": ["convert"],
      "where": [
        {"type": "equals", "attribute": "role", "value": "image"},
        {"type": "equals", "attribute": "values.acquisition", "value": 0}
      ]
    },
    {"type": "derived_from", "steps": ["measure"]}
  ]
}
```

The step model refuses an anchor that is not a secondary of the step, and a cycle between
anchors.

### What a selection must give

- A selection must give only nodes that the node argument accepts. The engine refuses the
  job when a selection gives another node, for example a plate for an argument that
  accepts an image. The engine does not drop the node.
- A primary selection can give no node. Then the step has no job, and this is not an
  error.
- A secondary selection for one node must give exactly one node for a job. When it gives
  two or more nodes, the engine refuses the job.
- A secondary selection for many nodes gives every node that it finds.
- A secondary selection can give no node. Then an optional node argument gets none, or
  an empty list. For a required node argument, the engine does not make the job. The job
  is a blocked job.
- An anchor that got no node gives no node. An anchor with many nodes starts the walk at
  every one of them.

The engine refuses one job and not the run. The engine makes the other jobs of the step.
A blocked job is not an error of the run. A step can have thousands of jobs, and one
node that is absent must not stop the other jobs.

### The order of the steps

A selection names only earlier steps of the workflow, in a `from` selection and in the
path of a `related` selection. The workflow model refuses three things:

- an id that no step has,
- the id of the step itself,
- the id of a later step.

So a step depends on another step when one of its selections names that step.

## Witness

[`mock/witnesses/selection_05.py`](../mock/witnesses/selection_05.py) and
[`mock/witnesses/selection_1x.py`](../mock/witnesses/selection_1x.py), one script for
each OME-Zarr version. One step, with the same selections in both versions, finds its
nodes from the node records, with a `from` selection and five `related` selections: the
images of row A, the label that was made from each image, the well above it, and the list of the labels under that well. An optional node argument
gets no node. The second image and the third image have no label, so their jobs are blocked jobs, and
the job of the first image is made. A selection that gives a plate for an image refuses the job of the plate,
and the job of the image is made.

The examples of this chapter are witnesses too. A test checks them against the `Step`
model, the `FromSelection` model and the `RelatedSelection` model.

```
uv run python -m mock.witnesses.selection_05
uv run python -m mock.witnesses.selection_1x
uv run pytest tests/test_documents.py
```
