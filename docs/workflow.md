# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step`, `Arm`, `ExcludeArm`, `WhenNodes`, `WhenPredicates` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version. The job, `Job`, is a shape of the
[task](task.md) chapter. The provenance, `Provenance`, is a shape of the
[changeset](changeset.md) chapter. The selection, `Selection`, is a shape of the
[selection](selection.md) chapter.

## Purpose

A user chains tasks into a workflow, and the framework runs the workflow on a
dataset. This chapter defines the workflow and the step.

A user, or a program that writes a workflow for a user, writes the workflow in the
shapes of this chapter. The implementer of the engine implements the rules: the engine
reads the steps and their arms when it creates the jobs.

## Mechanism

### The workflow

A workflow is a list of steps. A step can depend on another step: a selection of the step
names the other step. A step comes after every step that it depends on. The order of the
list means nothing else.

The workflow is a JSON document. The server stores one workflow for each dataset, see
[server](server.md). The engine receives the workflow with the records.

The workflow has no OME-Zarr version. The engine takes the version from the dataset
record.

### The step

A step is exactly one task. A converter is a step like any other. The workflow holds five
kinds of data for a step:

- an id,
- a name,
- the task: its task package, its name and the version of the task package,
- the values of the parameters,
- one selection for each node argument. See [selection](selection.md).

A step can also hold an `exclude`, arms, and the mark `temporary`. A run buries the
nodes of a temporary step when the run is complete, see [bury](bury.md).

A step answers two questions, each in one place:

- **Which nodes.** The primary selection and the `exclude` name the candidates of the
  step. A candidate is a node that the step works on.
- **Which parameters.** The `parameters` of the step and the arms give the parameters
  of each candidate. An arm never takes a node out.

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

### The exclude

A step can take nodes out of its primary selection. The `exclude` is a list of
conditions on the primary node. A node is not a candidate when one of the conditions
holds for it. A condition has one of two forms:

- `nodes`: a list of node references. The condition holds when the primary node is one
  of them.
- `where`: a list of predicates, as in a [selection](selection.md). The condition holds
  when every predicate holds for the primary node.

For example, the jobs of `segment` fail on two damaged images in every run. The user
names the two images in the `exclude`, and the next run is complete.

The user loses the nodes that the step created before for an excluded node. The node is
no longer a candidate, so no job has the provenance of these nodes. They are not
current, and the run deletes them, with each node that a job created from them. See
[run](run.md).

A run is for the whole dataset, see [server](server.md). The primary selection and the
`exclude` say which part of the dataset a step works on. The `exclude` is for one step.
The section "Excluded nodes and the later steps" says what a later step does.

### The arms

A step can have an ordered list of arms. An arm provides other values of the parameters
to the jobs of some candidates. For example, the jobs of `segment` fail on two images,
and the user provides a lower threshold for these two images. The user changes only
this step.

An arm has a condition, `when`, on the primary node of the job, and its own
`parameters`. The condition has the two forms of the `exclude`: `nodes` or `where`.

The engine reads the arms in order when it creates a job. The job takes the `parameters`
of the first arm that holds. When no arm holds, the job takes the `parameters` of the
step. So every candidate gets parameters.

The `parameters` of an arm are a full set of values, as the `parameters` of the step
are. A job of an arm takes no value from the `parameters` of the step, and the engine
merges nothing. The parameters of a task can be nested, and a merge of two nested values
has no clear rule.

A list of node references is only in an arm and in the `exclude`. A selection never
holds a list of node references.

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
  "exclude": [
    {"where": [{"type": "equals", "attribute": "values.row", "value": "H"}]}
  ],
  "arms": [
    {
      "when": {"nodes": [{"path": "plate.zarr/B/3/0"}, {"path": "plate.zarr/C/7/1"}]},
      "parameters": {"label_name": "nuclei", "threshold": 0.2}
    },
    {
      "when": {"where": [{"type": "equals", "attribute": "values.row", "value": "C"}]},
      "parameters": {"label_name": "nuclei", "threshold": 0.3}
    }
  ]
}
```

The image `plate.zarr/C/7/1` is in row C, and the two arms hold for it. The job takes
the `parameters` of the first arm. The images of row H are not candidates, and the step
has no job for them.

### Excluded nodes and the later steps

An `exclude` is for one step. A later step can still have the node as a candidate. When
the `exclude` leaves such a candidate with no node for a required node argument, the
candidate has no job. The candidate is a blocked candidate, as for every absent input.
See [selection](selection.md).

A blocked candidate does not make a run incomplete, see [run](run.md). So the user
writes one `exclude`, and the run is complete.

For example, `segment` of the dataset `screen` has an `exclude` for row H. Row H has 12
wells and 48 images. The step `measure` takes each image and its label. The step
`well_table` takes each well and the list of the tables of `measure` in the well, and
the list is required.

| step | jobs that run, rows A to G | row H | reason for row H |
| --- | --- | --- | --- |
| `segment` | 336 | 48 images are not candidates | The `exclude` of `segment` holds for the image. |
| `measure` | 336 | 48 blocked candidates | The images of row H have no label. |
| `well_table` | 84 | 12 blocked candidates | The wells of row H have no table of `measure`. |

No job runs on row H in any of the three steps, and no job failed. The run is complete.

- **A part of a well.** The `exclude` holds for one image of the well `H/1` only. Then
  `well_table` has a job for `H/1`, and the job takes the list of three tables.
- **A step that does not take the nodes of the excluded step.** A later step that takes
  only the image has its input, and has one job for each image of row H. The user
  writes an `exclude` in that step to leave row H out.

### A step on a part of the dataset

A user tries the parameters of a step on one well, and then runs the step on the other
wells (WD1). The user does the two actions with the primary selection of the step.

```json
{
  "id": "segment",
  "name": "Segment the nuclei",
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "parameters": {"label_name": "nuclei", "threshold": 0.3},
  "primary": {
    "type": "from",
    "steps": ["convert"],
    "where": [
      {"type": "equals", "attribute": "role", "value": "image"},
      {"type": "equals", "attribute": "values.row", "value": "A"},
      {"type": "equals", "attribute": "values.column", "value": "1"}
    ]
  }
}
```

- **The first tries.** The last two predicates select only the images of the well
  `A/1`, so only these 4 images are candidates. Each new value in the `parameters`
  deletes the labels of `A/1` and creates them again.
- **The other wells.** The user removes the last two predicates. The selection is not a
  part of a provenance, so the jobs of `A/1` have the same provenance as before, and
  the engine does not create them again. The engine creates the jobs of the other 380
  images.
- **A later try.** The other wells have labels, and the user tries a new value on
  `A/1`. The user writes one arm for the well `A/1` with the new value. The other wells
  retain their provenance, and the run changes only `A/1`.

### The step and the provenance

The engine writes the id of the step in each job of the step. The harness copies the id
from the job in the provenance of each new node. So a selection can name the nodes of one
step.

The provenance also holds the task, the values of the parameters and the inputs. So a
reader understands a node without the workflow.

## Witness

The examples of this chapter are witnesses. A test checks them against the `Workflow`
model and the `Step` model. The witnesses of the [changeset](changeset.md) chapter show
the step: the provenance on the new label names the step of the job. The witnesses of
the [selection](selection.md) chapter show an arm and an `exclude`: the arm provides the
`parameters` of one image, and the `exclude` takes two other images out.

```
uv run pytest tests/test_documents.py
uv run python -m mock.witnesses.changeset_05
uv run python -m mock.witnesses.changeset_1x
uv run python -m mock.witnesses.selection_05
uv run python -m mock.witnesses.selection_1x
```
