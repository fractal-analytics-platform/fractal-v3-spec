# Changeset

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/changeset/common.py) | every version | `Provenance`, `JobProvenance`, `ProbeProvenance`, `JobMark`, `AddValue` | |
| [`v0x.py`](../src/fractal_spec/models/changeset/v0x.py) | a 0.x dataset only | `Changeset0x`, `AddNode0x`, `TaskOutput0x` | [`task-output-0x`](../schemas/task-output-0x.schema.json) |
| | | `JobResult0x` | [`job-result-0x`](../schemas/job-result-0x.schema.json) |
| | | `FractalBlock0x` | [`fractal-block-0x`](../schemas/fractal-block-0x.schema.json) |
| [`v1x.py`](../src/fractal_spec/models/changeset/v1x.py) | a 1.x dataset only | `Changeset1x`, `AddNode1x`, `CreatedNode1x`, `TaskOutput1x` | [`task-output-1x`](../schemas/task-output-1x.schema.json) |
| | | `JobResult1x` | [`job-result-1x`](../schemas/job-result-1x.schema.json) |
| | | `ProvenanceTrait1x` | [`provenance-trait-1x`](../schemas/provenance-trait-1x.schema.json) |
| | | `JobMarkTrait1x` | [`job-mark-trait-1x`](../schemas/job-mark-trait-1x.schema.json) |

## Purpose

A [task](glossary.md#task) creates new [nodes](glossary.md#node), and the developer decides what each new node belongs to (T2).
Each new [node records](glossary.md#node-record) where it comes from (T2).

This [chapter](glossary.md#chapter) defines the [changeset](glossary.md#changeset), the [task output](glossary.md#task-output), the [job result](glossary.md#job-result) and the [provenance](glossary.md#provenance).
The changeset is what a task returns for one new node. The task output is the [document](glossary.md#document)
that holds the changesets of a task. The job result is the document that the [harness](glossary.md#harness)
writes for one [job](glossary.md#job). The provenance is what the harness writes on each new node. The [job
mark](glossary.md#job-mark) states which [run](glossary.md#run) and which job created the node.

The implementer of the harness implements this chapter. A task developer follows the
section "The task". The [apply](apply.md) reads the job result, [lists](glossary.md#list) each new node and
creates its node record.

## Mechanism

### Who writes what

Three parts write on disk, and each part writes in its own place.

- The [task](glossary.md#task) writes each new [node](glossary.md#node), in its folder. The task writes on no other node, so the
  [jobs](glossary.md#job) of one [step](glossary.md#step) can run at the same time.
- The [harness](glossary.md#harness) writes what the [framework](glossary.md#framework) states on each new node: the [Fractal trait](glossary.md#fractal-trait), the
  [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark). The harness has the job and the [changesets](glossary.md#changeset), and needs
  no other input.
- The [apply](apply.md) writes on the node that [lists](glossary.md#list) the new node.

### The task

A [task](glossary.md#task) writes its [task output](glossary.md#task-output), a JSON [document](glossary.md#document), in the file that the [harness](glossary.md#harness) names. The
task output holds a list of [changesets](glossary.md#changeset), one for each new [node](glossary.md#node). A changeset says what the
new node is, where the task wrote it, and which node the new node goes inside. Each
path in a changeset is relative to the [dataset](glossary.md#dataset). This is the task output of one [job](glossary.md#job) of
`segment` in 0.5:

```json
{
  "changesets": [
    {
      "type": "add_label",
      "output": "label",
      "name": "nuclei",
      "path": "plate.zarr/A/1/0/labels/nuclei",
      "parent": {"path": "plate.zarr/A/1/0"}
    }
  ],
  "warnings": []
}
```

A changeset names the [output](glossary.md#output) of the new node, in `output`. The name is a key of
`outputs` in the [task definition](glossary.md#task-definition). A task with `other_outputs` can create a node that no
output declares, and the changeset of such a node has no `output`.

A task output can also hold warnings. A warning is a text for a [user](glossary.md#user), from a task
that did not fail. The [framework](glossary.md#framework) decides nothing from a warning.

A task returns one changeset for each [exact output](glossary.md#exact-output). The [apply](apply.md) refuses the
[job result](glossary.md#job-result) when an exact output has no changeset.

A task with no exact output can return no changeset, for example a task that only
checks its input. The job is then applied with no node, and its [job line](glossary.md#job-line) in the
[ledger](ledger.md) is the only record of it. A [scan task](glossary.md#scan-task) can also return no changeset,
see [scan](scan.md).

A task that creates a node receives, as an input, the node that the new node goes
inside. In [1.x](glossary.md#1x) that node is a [collection](glossary.md#collection). In 0.5 that node is, for example, the image of
a label. The changeset names that node in `parent`, and the [apply](glossary.md#apply) reads it there.

A task can also create that node in the same job. Then the changeset of a node comes
after the changeset of the node that holds it. A scan task receives no node. So the
`parent` of its changeset is the dataset, `{"path": "."}`, or a node of the same task
output, for example the plate of a well.

One [command](glossary.md#command) can serve 0.5 and 1.x, with one task definition for each version. The task
reads the OME-Zarr version from an input. Then the task writes each new node, and its
changeset, in that version.

The task chooses the folder of each new node, by the rule of the version. In 0.5 the [role](glossary.md#role)
of the node fixes the folder. In 1.x the folder is free.

### The auxiliary node

An [auxiliary node](glossary.md#auxiliary-node) is a small JSON value that one [task](glossary.md#task) gives to a later task, for
example one time point of an image. It is a [node](glossary.md#node), so a [step](glossary.md#step) can select it. It has no
folder, so the task writes nothing on disk for it. The task returns the value in a
[changeset](glossary.md#changeset) of the type `add_value`, which is the same in 0.5 and in [1.x](glossary.md#1x):

```json
{
  "type": "add_value",
  "output": "region",
  "key": "t0",
  "parent": {"path": "plate/A1/0.zarr"},
  "fractal": {"role": "region"},
  "value": {"t": 0}
}
```

- The value is a JSON object. Its canonical form has at most 16 KiB. A task writes a
  larger list in a file, and the value holds the path of the file.
- The key is unique among the nodes of one [output](glossary.md#output) with the same parent. The key is the
  name of the node.
- The [node reference](glossary.md#node-reference) of the node is the path of `parent` and the id `<output>/<key>`,
  here `region/t0`.
- The `parent` can be any node, here an image. No document lists an auxiliary node.
- The changeset states the [Fractal trait](glossary.md#fractal-trait) of the node in `fractal`, with its [role](glossary.md#role), as a
  1.x changeset does.
- The [node record](glossary.md#node-record) holds the value. A task that takes the node receives the value in the
  [task input](glossary.md#task-input), in the [resolved node reference](glossary.md#resolved-node-reference).

### The harness

The [harness](glossary.md#harness) runs the [command](glossary.md#command) of the [task](glossary.md#task) and then reads the [task output](glossary.md#task-output). The harness
refuses the task output in two cases:

- the task output does not hold the [changesets](glossary.md#changeset) of the OME-Zarr version of the [job](glossary.md#job),
- a changeset names a [node](glossary.md#node) that is not on disk, also for a foreign output. The
  harness does not check a changeset `add_value`, because an auxiliary node has no folder.

A refused job fails, and has no [job result](glossary.md#job-result).

For each changeset, the harness writes the [Fractal trait](glossary.md#fractal-trait) and the [provenance](glossary.md#provenance) on the new
node. For a changeset of the type `add_value`, the harness writes nothing on disk. The
harness also changes no [document](glossary.md#document) that already holds a [hash](glossary.md#hash): a [scan task](glossary.md#scan-task) returns a node
that exists, and a person can give a [foreign node](glossary.md#foreign-node) the data of another node. The [apply](glossary.md#apply)
decides for such a node.

The provenance holds four kinds of data from the job:

- the version of the rules of the hash,
- the task and the version of its [task package](glossary.md#task-package),
- the values of the [parameters](glossary.md#parameter),
- the inputs: the node of the [primary node argument](glossary.md#primary-node-argument), and the node or the list of
  nodes of each [secondary node argument](glossary.md#secondary-node-argument), by name.

The provenance names each input by its [hash](glossary.md#hash), in the field `node`. Beside the hash, the
harness writes the [node reference](glossary.md#node-reference) that the job held: `path`, and `id` for an
[auxiliary node](glossary.md#auxiliary-node). The node reference is for a person who reads the document. The hash of
the job does not hold it, and the [engine](glossary.md#engine) compares only the hash.

A node reference in a provenance can be old. When the node of the hash is not at that
path on disk, the [ledger entry](glossary.md#ledger-entry) of the hash gives the path and the state of the
node. See [ledger](ledger.md).

Every new node of a job has the same provenance, because the provenance is the job. The
harness takes the provenance from the job, and the task output holds no provenance.

The provenance of a [probe](glossary.md#probe) has another form. It holds the version of the rules of the
hash, the id of the [scan](glossary.md#scan), the scan task with the version of its task package, and the
values of the parameters. It holds no input, because a scan task takes no node. See
[scan](scan.md).

The harness also writes the [job mark](glossary.md#job-mark) on each new node: the id of the [run](glossary.md#run) and the id of
the job. The job mark is apart from the provenance, because the [engine](glossary.md#engine) compares a
provenance and compares no id of a run or of a job. For a probe, the id of the run is
the id of the [scan request](glossary.md#scan-request).

Then the harness returns the job result: the job mark, the provenance, the changesets
and the warnings of the task, in one JSON document. The job result holds no absolute
folder, as the provenance holds none. So the job result of a job stays the same when a
[user](glossary.md#user) moves the [dataset](glossary.md#dataset). This is the job result of the same job of `segment`:

```json
{
  "job_mark": {
    "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
    "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02"
  },
  "provenance": {
    "scheme": 1,
    "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
    "parameters": {},
    "primary": {
      "name": "image",
      "node": "7713964a0a8d82d2dce59414a38537bced4046fa8f3d0987b15025237c303a8c",
      "path": "plate.zarr/A/1/0"
    },
    "secondary": {}
  },
  "changesets": [
    {
      "type": "add_label",
      "output": "label",
      "name": "nuclei",
      "path": "plate.zarr/A/1/0/labels/nuclei",
      "parent": {"path": "plate.zarr/A/1/0"}
    }
  ],
  "warnings": []
}
```

The harness gives the job result to the apply. Where the job result is between the
two, and in how many files, is for the implementation. Two rules hold:

- The apply finds the job result of a job from the id of the run and the id of the job.
- A job result is not state. After its apply, nothing reads the job result, and the
  implementation can remove it. The [ledger](ledger.md) holds the job mark and the
  provenance of the job.

### OME-Zarr 0.5

A 0.5 [changeset](glossary.md#changeset) has one type for each [role](glossary.md#role), because 0.5 [lists](glossary.md#list) each role in its own way.
The types are `add_plate`, `add_well`, `add_image`, `add_label` and `add_table`. The
role fixes the [node](glossary.md#node) that the new node goes inside and, below the root, its folder. The
[apply](apply.md) [chapter](glossary.md#chapter) has the rule of each type. For example, a label goes inside
its image, and its folder is `<image>/labels/<name>`.

So for a label the [task](glossary.md#task) receives the image only, and `parent` must be that image.

```json
{
  "type": "add_label",
  "output": "label",
  "name": "nuclei",
  "path": "plate.zarr/A/1/0/labels/nuclei",
  "parent": {"path": "plate.zarr/A/1/0"}
}
```

0.5 has no [traits](glossary.md#trait). The [harness](glossary.md#harness) writes the [Fractal block](glossary.md#fractal-block) in the [document](glossary.md#document) of the new node,
under the key `fractal` beside `ome`. The Fractal block holds the role, the free values,
the hash, the output, the path key, the provenance, the job mark and, for a foreign node,
`foreign: true`. The harness takes the role from the type of the changeset.

A 0.5 changeset can hold free values for the new node, for example
`"values": {"row": "A", "column": "1"}` for a well. The harness writes them in the
Fractal block.

```json
"fractal": {
  "role": "label",
  "values": {},
  "hash": "cd0a6310c9f14cc5793420e48fae46d685077ff4b01c7cc060eeb4efcbc4ddd9",
  "output": "label",
  "key": null,
  "provenance": {
    "scheme": 1,
    "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
    "parameters": {},
    "primary": {
      "name": "image",
      "node": "7713964a0a8d82d2dce59414a38537bced4046fa8f3d0987b15025237c303a8c",
      "path": "plate.zarr/A/1/0"
    },
    "secondary": {}
  },
  "job_mark": {
    "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
    "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02"
  }
}
```

### OME-Zarr 1.x

A [1.x](glossary.md#1x) [changeset](glossary.md#changeset) has one type, `add_node`, because 1.x [lists](glossary.md#list) every [node](glossary.md#node) in the same way.
The new node can have any type and any [role](glossary.md#role), and can go inside any [collection](glossary.md#collection). For
example, a label can go inside the well of its image.

```json
{
  "type": "add_node",
  "output": "label",
  "node": {
    "type": "multiscale",
    "id": "9d64ac2c-9a8c-4208-8b61-ca8921561ba2",
    "name": "0_nuclei",
    "path": "plate/A1/0_nuclei.zarr",
    "fractal": {"role": "label"}
  },
  "parent": {"path": "plate/A1"}
}
```

The folder of a 1.x node is free. The [task](glossary.md#task) creates the id of the new node, because the
task writes the [document](glossary.md#document) of the node and the document holds the id.

The [harness](glossary.md#harness) writes three [traits](glossary.md#trait) in the document of the new node:

- the [Fractal trait](glossary.md#fractal-trait),
- the [provenance](glossary.md#provenance) trait, with the type `https://fractal.example.org/v3/provenance`. It holds
  the [hash](glossary.md#hash), the [output](glossary.md#output) and the [path key](glossary.md#path-key) of the node, the provenance under the key
  `provenance` and, for a foreign node, `foreign: true`,
- the [job mark](glossary.md#job-mark) trait, with the type `https://fractal.example.org/v3/job-mark`.

The harness also names the Fractal [extension](glossary.md#extension) in the `extensionManifest` of the document.

## Examples

[`mock/examples/changeset_05.py`](../mock/examples/changeset_05.py) and
[`mock/examples/changeset_1x.py`](../mock/examples/changeset_1x.py), one script for each
OME-Zarr version.

```
uv run python -m mock.examples.changeset_05
uv run python -m mock.examples.changeset_1x
```
