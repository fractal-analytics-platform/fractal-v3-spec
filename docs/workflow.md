# Workflow

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Workflow`, `Step`, `Scan` | [`workflow`](../schemas/workflow.schema.json) |

The shapes are the same for every OME-Zarr version. The [job](glossary.md#job), `Job`, is a shape of the
[task](task.md) [chapter](glossary.md#chapter). The [provenance](glossary.md#provenance), `Provenance`, is a shape of the
[changeset](changeset.md) chapter. The [selection](glossary.md#selection), `Selection`, is a shape of the
[selection](selection.md) chapter.

## Purpose

A [user](glossary.md#user) chains [tasks](glossary.md#task) into a [workflow](glossary.md#workflow), and the [framework](glossary.md#framework) runs the workflow on a
[dataset](glossary.md#dataset). This [chapter](glossary.md#chapter) defines the workflow and the [step](glossary.md#step).

A user, or a program that writes a workflow for a user, writes the workflow in the
shapes of this chapter. The implementer of the [engine](glossary.md#engine) implements the rules: the engine
reads the steps when it creates the [jobs](glossary.md#job).

## Mechanism

### The workflow

A [workflow](glossary.md#workflow) is a list of [steps](glossary.md#step). A step can depend on another step: a [selection](glossary.md#selection) of the step
names the other step. A step comes after every step that it depends on. The order of the
list means nothing else.

A workflow can also hold scans, filters and [sources](glossary.md#source). A [scan](glossary.md#scan) is one use of a [scan task](glossary.md#scan-task),
which looks at the outside of the [dataset](glossary.md#dataset), see [scan](scan.md). A [filter](glossary.md#filter) is a [condition](glossary.md#condition)
with a name, and a source is a list of entries of `from` with a name. The steps use the
three by name. A scan depends on no step, and the order of the scans means nothing.

The workflow is a JSON [document](glossary.md#document). The [server](glossary.md#server) stores one workflow for each dataset, see
[server](server.md). The [engine](glossary.md#engine) receives the workflow with the [records](glossary.md#record).

The workflow has no OME-Zarr version. The engine takes the version from the [dataset
record](glossary.md#dataset-record).

### The step

A [step](glossary.md#step) is exactly one [task](glossary.md#task). A [converter](glossary.md#converter) is a [scan](glossary.md#scan) and a step, see
[converter](converter.md). The
[workflow](glossary.md#workflow) holds six kinds of data for a step:

- an id,
- a name,
- the task: its [task package](glossary.md#task-package), its name and the version of the task package,
- the values of the [parameters](glossary.md#parameter),
- one [selection](glossary.md#selection) for each [node argument](glossary.md#node-argument), see [selection](selection.md),
- the mark `temporary`.

The [clear](glossary.md#clear) removes the data of the [nodes](glossary.md#node) of a [temporary step](glossary.md#temporary-step) when each step that can
take them is [closed](glossary.md#closed-step), see [clear](clear.md).

The primary selection names the [candidates](glossary.md#candidate) of the step. A candidate is a node that the
step works on. Every [job](glossary.md#job) of the step takes the `parameters` of the step.

One task can be in two steps, for example a segmentation with two sets of parameters. So
each step has an id.

- The [user](glossary.md#user) writes the id, for example `segment` and `segment-low`. An id is one scan or
  one step of the workflow.
- An entry of `from` names a step by its id. A user who changes the id of a step also
  changes each entry that names the step.

```json
{
  "scans": [
    {
      "id": "convert_init",
      "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
      "parameters": {"raw_path": "/raw/scan1", "plate_name": "plate"}
    }
  ],
  "steps": [
    {
      "id": "convert",
      "name": "Convert the plate",
      "task": {"package": "example-tasks", "name": "convert_compute", "version": "1.0.0"},
      "parameters": {"compression": "zstd"},
      "primary": {"from": [{"scan": "convert_init", "output": "unit"}]}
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

The id of a [step](glossary.md#step) is in no [hash](glossary.md#hash) and in no [provenance](glossary.md#provenance), see [node](node.md). The [engine](glossary.md#engine)
computes the step of a [node](glossary.md#node) from the [workflow](glossary.md#workflow). The [selections](glossary.md#selection) are in no hash either.
So a change of a selection, or a new step with the same [task](glossary.md#task), the same [parameters](glossary.md#parameter) and
the same nodes, creates no node again.

### The binding of a writable node argument

An [output](glossary.md#output) of a [task](glossary.md#task) goes inside the [node](glossary.md#node) of a [writable](glossary.md#writable) [node argument](glossary.md#node-argument), see
[task](task.md). A [secondary node argument](glossary.md#secondary-node-argument) can have a [default node](glossary.md#default-node). Then the [step](glossary.md#step)
writes no [selection](glossary.md#selection) for it, as the step `segment` above: each label goes inside the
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

The [hash](glossary.md#hash) of a [job](glossary.md#job) holds every node of the job. So the labels of this step are other
nodes than the labels in the wells.

### The filters

A [filter](glossary.md#filter) is a [condition](glossary.md#condition) with a name. The field `filters` of the [workflow](glossary.md#workflow) holds the
filters, by name. A `where` names a filter with `{"filter": "low_signal"}`, at every
level of its tree. The condition holds when the condition of the filter holds. So a
filter selects the [nodes](glossary.md#node) for which its condition holds.

- The `where` of a [selection](glossary.md#selection) and the `where` of a [relation](glossary.md#relation) can name a filter.
- The `where` of a `has_derived` and the `where` of a [node argument](glossary.md#node-argument) read [attributes](glossary.md#attribute)
  only, and they name no filter.
- A filter names no other filter.
- The workflow model refuses the name of a filter that the workflow does not hold.

The [engine](glossary.md#engine) puts the condition of the filter in the place of each name before it
resolves a selection. A filter that reads free values, for example the row and the column, holds
for the same nodes after a change of the paths.

### The sources

A [source](glossary.md#source) is a list of entries of `from` with a name. The field `sources` of the
[workflow](glossary.md#workflow) holds the sources, by name. A `from` names a source with the entry
`{"source": "labels"}`. The entry gives the [nodes](glossary.md#node) of every entry of the source.

- A source holds entries of [steps](glossary.md#step) only, with or without an [output](glossary.md#output).
- A `from` of a [selection](glossary.md#selection), of a [relation](glossary.md#relation) and of a `has_derived` can name a source, also
  beside other entries.
- The workflow model refuses the name of a source that the workflow does not hold.

A selection that names a [filter](glossary.md#filter) or a source names their steps. So each step of a
filter or of a source must be earlier than the step of the selection, see
[selection](selection.md).

### Other parameters for some nodes

A [step](glossary.md#step) has one set of [parameters](glossary.md#parameter). A [user](glossary.md#user) who needs other values for some [nodes](glossary.md#node) writes
a second step with the same [task](glossary.md#task). For example, the [jobs](glossary.md#job) of `segment` fail on two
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
  "scans": [
    {
      "id": "convert_init",
      "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
      "parameters": {"raw_path": "/raw/scan1", "plate_name": "plate"}
    }
  ],
  "steps": [
    {
      "id": "convert",
      "name": "Convert the plate",
      "task": {"package": "example-tasks", "name": "convert_compute", "version": "1.0.0"},
      "parameters": {"compression": "zstd"},
      "primary": {"from": [{"scan": "convert_init", "output": "unit"}]}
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

- **The two steps share no node.** The step `segment` leaves the nodes of the [filter](glossary.md#filter) out
  with `not`. Without the `not`, two jobs write the label of one image at one path, and
  at most one of the two jobs is an [applied job](glossary.md#applied-job), see [apply](apply.md).
- **The later step names the two steps.** The step `measure` takes the label of each
  image from the [source](glossary.md#source) `labels`. A later step that names only `segment` has a [blocked
  candidate](glossary.md#blocked-candidate) for each image of the filter.

The user loses the labels that `segment` created before for the two images. The two
images are no longer [candidates](glossary.md#candidate) of `segment`, so no job of the [workflow](glossary.md#workflow) has the [hash](glossary.md#hash) of
these labels. The [run](glossary.md#run) deletes them, with each node that a job created from them. See
[run](run.md).

### A step on a part of the dataset

A [user](glossary.md#user) tries the [parameters](glossary.md#parameter) of a [step](glossary.md#step) on one well, and then runs the step on the other
wells (WD1). The user does the two actions with the `where` of the primary [selection](glossary.md#selection).

```json
{
  "from": [{"step": "convert", "output": "image"}],
  "where": [
    {"type": "equals", "attribute": "values.row", "value": "A"},
    {"type": "equals", "attribute": "values.column", "value": "1"}
  ]
}
```

- **The first tries.** The [condition](glossary.md#condition) selects only the 4 images of the well `A/1`. Each
  new value in the `parameters` deletes the labels of `A/1` and creates them again.
- **The other wells.** The user removes the condition. The selection is in no [hash](glossary.md#hash), so
  the [jobs](glossary.md#job) of `A/1` have the same hash as before, and the [engine](glossary.md#engine) does not create them
  again. The engine creates the jobs of the other 380 images.
- **A later try.** The other wells have labels, and the user tries a new value on
  `A/1`. The user writes a [filter](glossary.md#filter) for the well `A/1` and a second step, as in the section
  before. The other wells retain their labels, and the [run](glossary.md#run) changes only `A/1`.

### A node that a step leaves out, and the later steps

A `where` is for one [step](glossary.md#step). A later step can still have the [node](glossary.md#node) as a [candidate](glossary.md#candidate). When
the [node argument](glossary.md#node-argument) of such a candidate is required and gets no node, the candidate has
no [job](glossary.md#job). The candidate is a [blocked candidate](glossary.md#blocked-candidate), as for every absent input. See
[selection](selection.md).

A blocked candidate does not make a [run](glossary.md#run) incomplete, see [run](run.md). So the [user](glossary.md#user)
writes one [condition](glossary.md#condition), and the run is complete.

For example, the primary [selection](glossary.md#selection) of `segment` leaves row H out. Row H has 12 wells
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
row H. The user names the same [filter](glossary.md#filter) in that step to leave row H out.

## Examples

A test checks the [examples](glossary.md#examples) of this [chapter](glossary.md#chapter) against the `Workflow` model, the `Step`
model and the `FromSelection` model. Other tests check the [filters](glossary.md#filter), the [sources](glossary.md#source) and the
order of the [steps](glossary.md#step).

```
uv run pytest tests/test_documents.py tests/test_models.py
```
