# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version. The job, `Job`, is a shape of the
[task](task.md) chapter. The provenance, `Provenance`, is a shape of the
[changeset](changeset.md) chapter. The selection, `Selection`, is a shape of the
[selection](selection.md) chapter.

## Purpose

A user chains tasks into a workflow, and the framework runs the workflow on a
dataset. This chapter defines the workflow and the step.

A user, or a program that writes a workflow for a user, writes the workflow in the
shapes of this chapter. The implementer of the engine implements the rules: the engine
reads the steps when it creates the jobs.

## Mechanism

### The workflow

A workflow is a list of steps. A step can depend on another step: a selection of the step
names the other step. A step comes after every step that it depends on. The order of the
list means nothing else.

A workflow can also hold filters and sources. A filter is a condition with a name, and a
source is a list of entries of `from` with a name. The steps use the two by name.

The workflow is a JSON document. The server stores one workflow for each dataset, see
[server](server.md). The engine receives the workflow with the records.

The workflow has no OME-Zarr version. The engine takes the version from the dataset
record.

### The step

A step is exactly one task. A converter is two steps, see [converter](converter.md). The
workflow holds six kinds of data for a step:

- an id,
- a name,
- the task: its task package, its name and the version of the task package,
- the values of the parameters,
- one selection for each node argument, see [selection](selection.md),
- the mark `temporary`.

A run buries the nodes of a temporary step when the run is complete, see
[bury](bury.md).

The primary selection names the candidates of the step. A candidate is a node that the
step works on. Every job of the step takes the `parameters` of the step.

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
      "primary": {"from": [{"dataset": true}]}
    },
    {
      "id": "segment",
      "name": "Segment the nuclei",
      "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
      "parameters": {"label_name": "nuclei"},
      "primary": {"from": [{"step": "convert", "output": "image"}]}
    }
  ]
}
```

### The step and the hash

The id of a step is in no hash and in no provenance, see [node](node.md). The engine
computes the step of a node from the workflow. The selections are in no hash either.
So a change of a selection, or a new step with the same task, the same parameters and
the same nodes, creates no node again.

### The binding of a writable node argument

An output of a task goes inside the node of a writable node argument, see
[task](task.md). A secondary node argument can have a default node. Then the step
writes no selection for it, as the step `segment` above: each label goes inside the
well of its image.

A step binds another node with a selection. In this step, each label goes inside a
plate that the step `make_label_plate` created:

```json
{
  "id": "segment",
  "name": "Segment the nuclei",
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "parameters": {"label_name": "nuclei"},
  "primary": {"from": [{"step": "convert", "output": "image"}]},
  "secondary": {
    "container": {"from": [{"step": "make_label_plate", "output": "plate"}]}
  }
}
```

The hash of a job holds every node of the job. So the labels of this step are other
nodes than the labels in the wells.

### The filters

A filter is a condition with a name. The field `filters` of the workflow holds the
filters, by name. A `where` names a filter with `{"filter": "low_signal"}`, at every
level of its tree. The condition holds when the condition of the filter holds. So a
filter selects the nodes for which its condition holds.

- The `where` of a selection and the `where` of a relation can name a set.
- The `where` of a `has_derived` and the `where` of a node argument read attributes
  only, and they name no filter.
- A filter names no other filter.
- The workflow model refuses the name of a filter that the workflow does not hold.

The engine puts the condition of the filter in the place of each name before it
resolves a selection. A filter that reads free values, for example the row and the column, holds
for the same nodes after a change of the paths.

### The sources

A source is a list of entries of `from` with a name. The field `sources` of the
workflow holds the sources, by name. A `from` names a source with the entry
`{"source": "labels"}`. The entry gives the nodes of every entry of the source.

- A source holds entries of steps only, with or without an output.
- A `from` of a selection, of a relation and of a `has_derived` can name a source, also
  beside other entries.
- The workflow model refuses the name of a source that the workflow does not hold.

A selection that names a filter or a source names their steps. So each step of a
filter or of a source must be earlier than the step of the selection, see
[selection](selection.md).

### The checks when a user saves a workflow

The workflow model holds no task definition. The server has the task definitions, and
checks two more things when a user saves a workflow:

- Each entry of `from` with an `output` names an output that the task of the step
  declares, see [selection](selection.md).
- The `parameters` of each step follow the schema of the task definition.

The server refuses a workflow that fails a check. So a step with no candidate also
reports a wrong value.

A parameter value that a template of an output reads can itself be a template, see
[output](output.md). The predictor fills such a value for each job. So the engine
checks the filled value for each job, and the server does not check it.

### Other parameters for some nodes

A step has one set of parameters. A user who needs other values for some nodes writes
a second step with the same task. For example, the jobs of `segment` fail on two
images, and the user provides a lower threshold for these two images.

```json
{
  "filters": {
    "low_signal": {
      "type": "equals",
      "attribute": "path",
      "value": ["plate/B3/0.zarr", "plate/C7/1.zarr"]
    }
  },
  "sources": {
    "labels": [
      {"step": "segment", "output": "label"},
      {"step": "segment-low", "output": "label"}
    ]
  },
  "steps": [
    {
      "id": "convert",
      "name": "Convert the plate",
      "task": {"package": "example-tasks", "name": "convert", "version": "1.0.0"},
      "parameters": {"source": "/raw/screen"},
      "primary": {"from": [{"dataset": true}]}
    },
    {
      "id": "segment",
      "name": "Segment the nuclei",
      "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
      "parameters": {"label_name": "nuclei", "threshold": 0.5},
      "primary": {
        "from": [{"step": "convert", "output": "image"}],
        "where": {"not": {"filter": "low_signal"}}
      }
    },
    {
      "id": "segment-low",
      "name": "Segment the nuclei, low signal",
      "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
      "parameters": {"label_name": "nuclei", "threshold": 0.2},
      "primary": {
        "from": [{"step": "convert", "output": "image"}],
        "where": {"filter": "low_signal"}
      }
    },
    {
      "id": "measure",
      "name": "Measure the nuclei",
      "task": {"package": "example-tasks", "name": "measure", "version": "1.0.0"},
      "parameters": {},
      "primary": {"from": [{"step": "convert", "output": "image"}]},
      "secondary": {
        "label": {"related": [{"type": "derived_from", "from": [{"source": "labels"}]}]}
      }
    }
  ]
}
```

- **The two steps share no node.** The step `segment` leaves the nodes of the filter out
  with `not`. Without the `not`, two jobs write the label of one image at one path, and
  the apply refuses the two jobs, see [apply](apply.md).
- **The later step names the two steps.** The step `measure` takes the label of each
  image from the source `labels`. A later step that names only `segment` has a blocked
  candidate for each image of the filter.

The user loses the labels that `segment` created before for the two images. The two
images are no longer candidates of `segment`, so no job of the workflow has the hash of
these labels. The run deletes them, with each node that a job created from them. See
[run](run.md).

### A step on a part of the dataset

A user tries the parameters of a step on one well, and then runs the step on the other
wells (WD1). The user does the two actions with the `where` of the primary selection.

```json
{
  "from": [{"step": "convert", "output": "image"}],
  "where": [
    {"type": "equals", "attribute": "values.row", "value": "A"},
    {"type": "equals", "attribute": "values.column", "value": "1"}
  ]
}
```

- **The first tries.** The condition selects only the 4 images of the well `A/1`. Each
  new value in the `parameters` deletes the labels of `A/1` and creates them again.
- **The other wells.** The user removes the condition. The selection is in no hash, so
  the jobs of `A/1` have the same hash as before, and the engine does not create them
  again. The engine creates the jobs of the other 380 images.
- **A later try.** The other wells have labels, and the user tries a new value on
  `A/1`. The user writes a filter for the well `A/1` and a second step, as in the section
  before. The other wells retain their labels, and the run changes only `A/1`.

### A node that a step leaves out, and the later steps

A `where` is for one step. A later step can still have the node as a candidate. When
the node argument of such a candidate is required and gets no node, the candidate has
no job. The candidate is a blocked candidate, as for every absent input. See
[selection](selection.md).

A blocked candidate does not make a run incomplete, see [run](run.md). So the user
writes one condition, and the run is complete.

For example, the primary selection of `segment` leaves row H out. Row H has 12 wells
and 48 images. The step `measure` takes each image and its label. The step `well_table`
takes each well and the list of the tables of `measure` in the well, and the list is
required.

| step | jobs that run, rows A to G | row H | reason for row H |
| --- | --- | --- | --- |
| `segment` | 336 | 48 images are not candidates | The `where` of `segment` does not hold for the image. |
| `measure` | 336 | 48 blocked candidates | The images of row H have no label. |
| `well_table` | 84 | 12 blocked candidates | The wells of row H have no table of `measure`. |

No job runs on row H in any of the three steps, and no job failed. The run is complete.
A later step that takes only the image has its input, and has one job for each image of
row H. The user names the same filter in that step to leave row H out.

## Witness

The examples of this chapter are the witness. A test checks them against the
`Workflow` model, the `Step` model and the `FromSelection` model. Other tests check the
filters, the sources and the order of the steps.

```
uv run pytest tests/test_documents.py tests/test_models.py
```
