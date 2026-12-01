# Changeset

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/changeset/common.py) | every version | `Provenance`, `JobMark` | |
| [`v0x.py`](../src/fractal_spec/models/changeset/v0x.py) | a 0.x dataset only | `Changeset0x`, `TaskOutput0x` | [`task-output-0x`](../schemas/task-output-0x.schema.json) |
| | | `JobResult0x` | [`job-result-0x`](../schemas/job-result-0x.schema.json) |
| | | `FractalBlock0x` | [`fractal-block-0x`](../schemas/fractal-block-0x.schema.json) |
| [`v1x.py`](../src/fractal_spec/models/changeset/v1x.py) | a 1.x dataset only | `Changeset1x`, `CreatedNode1x`, `TaskOutput1x` | [`task-output-1x`](../schemas/task-output-1x.schema.json) |
| | | `JobResult1x` | [`job-result-1x`](../schemas/job-result-1x.schema.json) |
| | | `ProvenanceTrait1x` | [`provenance-trait-1x`](../schemas/provenance-trait-1x.schema.json) |
| | | `JobMarkTrait1x` | [`job-mark-trait-1x`](../schemas/job-mark-trait-1x.schema.json) |

## Purpose

A task makes new nodes, and the developer decides what each new node belongs to (T2).
Each new node records where it comes from (T2).

This chapter defines the changeset, the task output, the job result and the provenance.
The changeset is what a task returns for one new node. The task output is the document
that holds the changesets of a task. The job result is the document that the harness
gives for one job. The provenance is what the harness writes on each new node. The job
mark states which run and which job made the node.

This chapter does not list a new node and does not make a node record.
The [apply](apply.md) does both.

## Mechanism

### Who writes what

Three parts write on disk, and each part writes in its own place.

- The task writes each new node, in its folder. The task writes on no other node, so the
  jobs of one step can run at the same time.
- The harness writes what Fractal states on each new node: the Fractal trait, the
  provenance and the job mark. The harness has the job and the changesets, and needs nothing else.
- The [apply](apply.md) writes on the node that lists the new node.

### The task

A task writes its task output, a JSON document, in the file that the harness names. The
task output holds a list of changesets, one for each new node. A changeset says what the
new node is, where the task wrote it, and which node the new node goes inside. Each
path in a changeset is relative to the dataset.

A task output can also hold warnings. A warning is a text for a person, from a task
that did not fail. Fractal decides nothing from a warning.

A task must return at least one changeset. The engine knows that a job ran only from a
node with the provenance of the job. A job with no new node leaves nothing that the
engine can compare. So a task that only checks its input makes a node too, for example
a table that holds its verdict (TD2). Only a converter that runs again can return no
changeset, see [converter](converter.md).

A task that makes a node receives, as an input, the node that the new node goes inside.
In 1.x that node is a collection. In 0.5 it is the image of a label. So the changeset
always names that node, and the apply finds nothing itself.

A task can also make that node in the same job. For example, a converter makes a plate
and then its wells. Then the changeset of a node comes after the changeset of the node
that holds it.

One command can serve 0.x and 1.x, with one task definition for each version. The task
reads the OME-Zarr version from an input. Then the
task writes each new node, and its changeset, in that version.

The task chooses the folder of each new node, by the rule of the version. In 0.x the role
of the node fixes the folder. In 1.x the folder is free.

### The harness

The harness runs the command of the task and then reads the task output. The harness
refuses a task output that does not hold the changesets of the OME-Zarr version of the
job. The harness refuses a task output with no changeset, apart from a job with
`again: true`. The harness also refuses a changeset for a node that the task did not write. A
refused job fails, and has no job result.

For each changeset, the harness writes the Fractal trait and the provenance on the new
node. The provenance holds four things from the job:

- the id of the step,
- the task and the version of its task package,
- the values of the parameters,
- the inputs: the node of the primary node argument, and the node or the list of nodes
  of each secondary node argument, by name.

Every new node of a job has the same provenance, because the provenance is the job. The
task states nothing about it.

The harness also writes the job mark on each new node: the id of the run and the id of
the job. The job mark is apart from the provenance, because the engine compares a
provenance and compares no id of a run or of a job.

Then the harness gives the job result: the job mark, the provenance, the changesets and
the warnings of the task, in one JSON document. The job result holds no absolute folder,
as the provenance holds none. So the job result of a job stays the same when a person
moves the dataset.

The harness writes the job result in the dataset, in one file for each job. The id of
the run and the id of the job give the place of the file:

```
fractal/job-results/<id of the run>/<id of the job>.json
```

So the job results of one run are in one folder, and a later run writes over no job
result.

### OME-Zarr 0.5

A 0.x changeset has one type for each role, because 0.x lists each role in its own way.
The types are `add_plate`, `add_well`, `add_image`, `add_label` and `add_table`. The
role fixes the node that the new node goes inside and, below the root, its folder. The
[apply](apply.md) chapter has the rule of each type. For example, a label goes inside
its image, and its folder is `<image>/labels/<name>`.

So for a label the task receives the image only, and `inside` is that image. No other
node is correct.

```json
{
  "type": "add_label",
  "name": "nuclei",
  "path": "plate.zarr/A/1/0/labels/nuclei",
  "inside": {"path": "plate.zarr/A/1/0"}
}
```

0.x has no traits. The harness writes the Fractal block in the document of the new node,
under the key `fractal` beside `ome`. The Fractal block holds the role, the free values,
the provenance and the job mark. It can also hold a kept mark, see [node](node.md). The
harness takes the role from the type of the changeset.

A 0.x changeset can hold free values for the new node, for example
`"values": {"row": "A", "column": "1"}` for a well. The harness writes them in the
Fractal block.

```json
"fractal": {
  "role": "label",
  "values": {},
  "provenance": {
    "step": "segment",
    "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
    "parameters": {},
    "primary": {"name": "image", "node": {"path": "plate.zarr/A/1/0", "id": null}},
    "secondary": {}
  },
  "job_mark": {
    "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
    "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02"
  }
}
```

### OME-Zarr 1.x

A 1.x changeset has one type, `add_node`, because 1.x lists every node in the same way.
The new node can have any type and any role, and can go inside any collection. For
example, a label can go inside the well of its image.

```json
{
  "type": "add_node",
  "node": {
    "type": "multiscale",
    "id": "9d64ac2c-9a8c-4208-8b61-ca8921561ba2",
    "name": "nuclei",
    "path": "plate/A1/0_nuclei.zarr",
    "fractal": {"role": "label"}
  },
  "inside": {"path": "plate/A1"}
}
```

The folder of a 1.x node is free. The task creates the id of the new node,
because the task writes the document of the node and the document holds the id.

The harness writes three traits in the document of the new node:

- the Fractal trait,
- the provenance trait, with the type `https://fractal.design/v3/provenance`,
- the job mark trait, with the type `https://fractal.design/v3/job-mark`.

The harness also names the Fractal extension in the `extensionManifest` of the document.

## Witness

[`mock/witnesses/changeset_05.py`](../mock/witnesses/changeset_05.py) and
[`mock/witnesses/changeset_1x.py`](../mock/witnesses/changeset_1x.py), one script for each
OME-Zarr version.

```
uv run python -m mock.witnesses.changeset_05
uv run python -m mock.witnesses.changeset_1x
```
