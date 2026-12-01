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

A step can also hold arms, and the mark `temporary`. A run buries the nodes of a
temporary step when the run is complete, see [bury](bury.md).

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

A step can have an ordered list of arms. An arm provides other values of the parameters
to the jobs of some nodes. For example, the jobs of `segment` fail on two images, and
the user provides a lower threshold for these two images. The user changes only this
step.

An arm has a condition, `when`, on the primary node of the job, and its own
`parameters`. The condition has one of two forms:

- `nodes`: a list of node references. The condition holds when the primary node is one
  of them.
- `where`: a list of predicates, as in a [selection](selection.md). The condition holds
  when every predicate holds for the primary node.

The engine reads the arms in order when it creates a job. The job takes the `parameters`
of the first arm that holds. When no arm holds, the job takes the `parameters` of the
step.

The `parameters` of an arm are a full set of values, as the `parameters` of the step
are. A job of an arm takes no value from the `parameters` of the step, and the engine
merges nothing. The parameters of a task can be nested, and a merge of two nested values
has no clear rule.

A list of node references is only in an arm. A selection never holds a list of node
references.

An arm can hold `exclude` in place of `parameters`. When the first arm that holds is a
`exclude` arm, the engine does not create the job. The job is an excluded job.

A run is for the whole dataset, see [server](server.md). The arms say which part of
the dataset a step works on.

- A filter for a part of the dataset is an `exclude` arm of a step.
- An `exclude` arm can use predicates in place of paths, for example for the images of one
  row.
- An `exclude` arm also has a `when`.
- An `exclude` arm is for one step. The next section says what a later step does.

The user loses the nodes that an excluded job created in an earlier run: a run deletes
the nodes of an excluded job. A node is no longer current when an `exclude` arm holds for the
primary node of its job. The run also deletes each node that a job created from a
deleted node, see [run](run.md).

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
      "exclude": true
    }
  ]
}
```

The image `plate.zarr/C/7/1` is in row C, and the first two arms hold for it. The job
takes the `parameters` of the first arm. The engine creates no job for the images of row
H.

### An exclude arm and the later steps

An `exclude` arm is for one step. A later step has no arm from an earlier step. When an
`exclude` arm leaves a job of a later step with no node for a required node argument,
the job is a blocked job, as for every absent input. See [selection](selection.md).

A blocked job does not make a run incomplete, see [run](run.md). So the user writes one
`exclude` arm, and the run is complete.

For example, `segment` of the dataset `screen` has an `exclude` arm for row H. Row H has
12 wells and 48 images. The step `measure` takes each image and its label. The step
`well_table` takes each well and the list of the tables of `measure` in the well, and
the list is required.

| step | jobs that run, rows A to G | row H | reason for row H |
| --- | --- | --- | --- |
| `segment` | 336 | 48 excluded jobs | The `exclude` arm of `segment` holds for the image. |
| `measure` | 336 | 48 blocked jobs | The images of row H have no label. |
| `well_table` | 84 | 12 blocked jobs | The wells of row H have no table of `measure`. |

No job runs on row H in any of the three steps, and no job failed. The run is complete.

- **A part of a well.** The `exclude` arm holds for one image of the well `H/1` only.
  Then `well_table` has a job for `H/1`, and the job takes the list of three tables.
- **A step that does not take the nodes of the excluded jobs.** A later step that takes
  only the image has its input, and has one job for each image of row H. The user
  writes an `exclude` arm in that step to leave row H out.

### A step on a part of the dataset

A user tries the parameters of a step on one well, and then runs the step on the other
wells (WD1). The user does the two actions with two arms of the step.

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
      "when": {
        "where": [
          {"type": "equals", "attribute": "values.row", "value": "A"},
          {"type": "equals", "attribute": "values.column", "value": "1"}
        ]
      },
      "parameters": {"label_name": "nuclei", "threshold": 0.3}
    },
    {
      "when": {"where": [{"type": "exists", "attribute": "role"}]},
      "exclude": true
    }
  ]
}
```

- **The first tries.** The first arm holds the parameters for the well `A/1`. The second
  arm holds for every other image and excludes its job. Each new value in the first arm
  deletes the label of `A/1` and creates it again. Only the images of `A/1` have a
  job.
- **The other wells.** The user writes the last values in the `parameters` of the step
  and removes the two arms. The job of `A/1` has the same provenance as before, so
  the engine does not create it again. The engine creates the jobs of the other wells.
- **A later try.** The other wells have labels, and the user tries a new value on
  `A/1`. The step has only the first arm. The other wells retain their provenance, and
  the run changes only `A/1`.

A program that writes a workflow can write the two arms for the user.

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
the [selection](selection.md) chapter show the arms: two arms hold for one image, and
the first arm provides the `parameters`. An `exclude` arm holds for another image, and its
job is an excluded job.

```
uv run pytest tests/test_documents.py
uv run python -m mock.witnesses.changeset_05
uv run python -m mock.witnesses.changeset_1x
uv run python -m mock.witnesses.selection_05
uv run python -m mock.witnesses.selection_1x
```
