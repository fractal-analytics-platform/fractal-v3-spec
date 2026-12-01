# Selection

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/selection/common.py) | every version and the server | `Selection`, `DatasetSelection`, `FromSelection`, `RelatedSelection`, `Exists`, `NotExists`, `Equals`, `NotEquals`, `HasDerived`, `HasNoDerived`, `SiblingOf`, `DescendantOf`, `AncestorOf`, `DerivedFrom` | [`workflow`](../schemas/workflow.schema.json) |
| | | `SelectionCounts`, `NodeCounts` | [`selection-counts`](../schemas/selection-counts.schema.json) |

The shapes are the same for every OME-Zarr version. A selection is a part of a step, so
the schema of the workflow holds it. The step, `Step`, is a shape of the
[workflow](workflow.md) chapter.

## Purpose

A task takes nodes as input. A step says where its nodes come from, and the engine
finds the nodes. This chapter defines the selection: how a step finds the node of one
node argument.

The implementer of the engine implements this chapter. A user, or a program that writes
a workflow for a user, writes the selections of a step.

## Mechanism

### One selection for each node argument

A step has one selection for its primary node argument, and one for each secondary node
argument, by name.

- The primary selection is required, because the primary node argument is never
  optional. The engine creates one job for each node that the primary selection selects.
- An optional secondary node argument can have no selection. Then the node argument
  gets no node.

The engine resolves a selection from the node records. The engine opens no file of the
dataset, because the engine can be at another place than the dataset (principle 6).

### The three forms

A selection has one of three forms. The field `type` names the form.

- **`dataset`**: the dataset itself. The dataset is one node, so a step with this
  primary selection has one job. A converter has this primary selection.
- **`from`**: the nodes that one or more steps created. The selection holds the ids of
  the steps. A node belongs to a step when its provenance names the step. With several
  steps, the selection selects the nodes of all of them.
- **`related`**: the nodes that a walk reaches from a node of the job. Only a secondary
  selection has this form.

The example of the [workflow](workflow.md) chapter has these two steps:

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

The step `convert` created the plate, the well and the image. A `from` selection has a
list of predicates, `where`, that says which of these nodes it selects. Every predicate
must hold for a node. The second example above selects only the images.

A selection can have any number of predicates, also several on one attribute. A predicate
reads one attribute of the node record. A predicate has one of four forms:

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

So a predicate on an image can read a value of its well. This selection selects the
images of row B:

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

These four forms read nothing along the provenance. A label does not get a value of the
image that it was created from. A filter of the path of a `related` selection has
predicates too.

Two more forms read the nodes that a job created from the node. A task states a verdict
about a node only with a new node, for example a table with the free value `qc` (TD2).
A later step takes or leaves the node by that verdict.

| form | holds when |
| --- | --- |
| `has_derived` | a named step created, from the node, a node for which every predicate holds |
| `has_no_derived` | no named step created such a node from the node |

A job created a node from another node when the provenance has the other node as an
input, primary or secondary. The two forms hold `steps` and `where`, and their `where`
has only the four forms above. This selection selects the images that the step `check`
passed:

```json
{
  "type": "from",
  "steps": ["convert"],
  "where": [
    {"type": "equals", "attribute": "role", "value": "image"},
    {
      "type": "has_derived",
      "steps": ["check"],
      "where": [{"type": "equals", "attribute": "values.qc", "value": "passed"}]
    }
  ]
}
```

### The related selection

A primary selection selects many nodes, one for each job. A secondary selection often
must select the one node that belongs to the primary node of the job. A `from`
selection cannot select this node, because a `from` selection does not read the primary
node of the job. A `related` selection can, because a `related` selection is a walk
from a node of the job.

A `related` selection has an anchor and a path.

- The anchor is where the walk starts. With no anchor, the walk starts at the primary
  node of the job. An anchor can also be the name of another secondary node argument of
  the step. Then the engine resolves that argument first, and the walk starts at its
  node.
- The path is a list of filters. Each filter maps a set of nodes to a set of nodes.

| filter | returns |
| --- | --- |
| `sibling_of` | the other nodes with the same parent |
| `descendant_of` | every node under the node, at every level |
| `ancestor_of` | every node above the node, at every level |
| `derived_from` | the nodes whose provenance has the node as an input, primary or secondary |

Each filter has `steps` and can have `where`. The two fields limit the set that the
filter returns: a node stays when one of the named steps created it and every predicate holds.
The next filter starts from the nodes that stay. The selection selects the nodes that
stay after the last filter. Every filter of a path names its steps, so a step of the
workflow depends only on steps that its selections name.

This selection selects the label `nuclei` that the step `segment` created from the image
of the job. The selection is the same in 0.5 and in 1.x, because `derived_from` does
not read the tree:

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
selects the table that the step `measure` created from the image with acquisition 0 in
the well of the job:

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

### What a selection must select

- A selection must select only nodes that the node argument accepts. The engine refuses
  the job when a selection selects another node, for example a plate for an argument that
  accepts an image. The engine does not drop the node.
- A primary selection can select no node. Then the step has no job, and this is not an
  error.
- A secondary selection for one node must select exactly one node for a job. When it
  selects two or more nodes, the engine refuses the job.
- A secondary selection for many nodes selects every node that it finds.
- A secondary selection can select no node. Then an optional node argument gets none, or
  an empty list. For a required node argument, the engine does not create the job. The
  candidate is a blocked candidate.
- With an anchor that got no node, the selection selects no node. An anchor with many
  nodes starts the walk at every one of them.

The engine refuses one job and not the run. The engine creates the other jobs of the
step. A blocked candidate is not an error of the run, and does not make the run incomplete,
see [run](run.md). A step can have thousands of jobs, and one node that is absent must
not stop the other jobs.

### The order of the steps

A selection names only earlier steps of the workflow: in a `from` selection, in the
path of a `related` selection, and in a predicate on the derived nodes. The condition
of an arm follows the same rule. The workflow model refuses three ids:

- an id that no step has,
- the id of the step itself,
- the id of a later step.

A step depends on another step when one of its selections names that step.

### The selection counts

A user who writes a step must see what its selections select, before a run (U1). The
engine returns the selection counts of a step, from the workflow and the node records as
they are now. The selection counts change nothing.

- For the primary selection, the selection counts hold the number of candidates, and
  the number of nodes that the `exclude` of the step takes out.
- For each secondary selection, the selection counts hold three numbers: the
  candidates that get no node, one node, and two or more nodes.
- A `related` selection has these three numbers after each filter of its path.

```json
{
  "step": "measure",
  "primary": 3,
  "secondary": {"label": [{"none": 2, "one": 1, "many": 0}]}
}
```

With the numbers after each filter, the user sees which filter of a path returns too
many nodes, or none. A node argument that takes one node needs one node for every
primary node. The selection counts are
zero for a step that selects from a step with no node yet. The preview holds the number
of jobs of each step, see [run](run.md).

## Witness

[`mock/witnesses/selection_05.py`](../mock/witnesses/selection_05.py) and
[`mock/witnesses/selection_1x.py`](../mock/witnesses/selection_1x.py), one script for
each OME-Zarr version. One step, with the same selections in both versions, finds its
nodes from the node records, with a `from` selection and five `related` selections: the
images of row A, the label that was created from each image, the well above it, and the
list of the labels under that well. An optional node argument gets no node. The second
image and the third image have no label, so they are blocked candidates, and the job of
the first image is created. A selection that selects a plate for an image refuses the
job of the plate, and the job of the image is created.

The examples of this chapter are witnesses too. A test checks them against the `Step`
model, the `FromSelection` model, the `RelatedSelection` model and the
`SelectionCounts` model. The mock shows no predicate on the derived nodes and no
selection counts.

```
uv run python -m mock.witnesses.selection_05
uv run python -m mock.witnesses.selection_1x
uv run pytest tests/test_documents.py
```
