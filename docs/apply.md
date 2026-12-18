# Apply changesets

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/apply/common.py) | every version | `ApplyInput`, `JobToApply` | [`apply-input`](../schemas/apply-input.schema.json) |
| | | `ApplyResult`, `Refusal` | [`apply-result`](../schemas/apply-result.schema.json) |

The [apply](glossary.md#apply) reads the [job results](glossary.md#job-result) of the [changeset](changeset.md) [chapter](glossary.md#chapter), writes the
lines of the [ledger](ledger.md) and creates the [node records](glossary.md#node-record) of the [node](node.md)
chapter.

## Purpose

A [task](glossary.md#task) only reports a new [node](glossary.md#node) in a [changeset](glossary.md#changeset) (T2). A new node must be part of the
[dataset](glossary.md#dataset) before a later [job](glossary.md#job) can select it. The [apply](glossary.md#apply) does what the changeset states.

This [chapter](glossary.md#chapter) defines the [system task](glossary.md#system-task) apply changesets, named the apply for short, with
the [apply input](glossary.md#apply-input), the [refusals](glossary.md#refusal) and the [apply result](glossary.md#apply-result). The apply is a system task: a job of
the [framework](glossary.md#framework) that [runs](glossary.md#run) where the dataset is.

The implementer of the apply implements this chapter.

## Mechanism

### The apply input

The [apply](glossary.md#apply) runs on the [job results](glossary.md#job-result) of a set of [jobs](glossary.md#job), after every job of the set has
ended. In a [run](glossary.md#run), the [loop](glossary.md#loop) chooses the set: each job with a [waiting job
result](glossary.md#waiting-job-result). Other jobs of the run can run during an apply.

Only one apply runs at a time for a [dataset](glossary.md#dataset), and a [task](glossary.md#task) writes no [list](glossary.md#list). So only
one writer changes the lists and the [ledger](glossary.md#ledger).

The apply receives one [document](glossary.md#document), the [apply input](glossary.md#apply-input):

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"},
  "jobs": [
    {
      "job": {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
        "hash": "540e9f0a3ea937173eae79751fe8e564bdfb057c6bbfb4e90d2ec35a1a58309d",
        "step": "segment",
        "ome_zarr_version": "1.0",
        "dataset_folder": "/data/screen",
        "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
        "command": "segment",
        "primary": {
          "name": "image",
          "node": {
            "path": "plate/A1/0.zarr",
            "hash": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
          }
        },
        "secondary": {
          "container": {
            "path": "plate/A1",
            "hash": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"
          }
        },
        "parameters": {"label_name": "nuclei", "threshold": 0.5}
      },
      "outputs": {
        "label": {
          "type": "multiscale",
          "role": "label",
          "name": "0_nuclei",
          "path": "plate/A1/0_nuclei.zarr",
          "parent": {"path": "plate/A1"},
          "hash": "be5580162abc5aa9453870fad83ee04ec16369e0250c586389ca56dc5bb74963"
        }
      },
      "foreign": []
    }
  ]
}
```

- `dataset` is the [dataset record](glossary.md#dataset-record).
- `job` is the job as the [engine](glossary.md#engine) created it, or the job of a [probe](glossary.md#probe).
- `outputs` holds the [node](glossary.md#node) of each [exact output](glossary.md#exact-output) of the job, as the
  [prediction](output.md) states it.
- `foreign` names each [output](glossary.md#output) of the task that has the mark `foreign`.

The apply input holds no [node record](glossary.md#node-record). The apply reads the job results, the documents of
the nodes and the ledger. The apply finds the job result of a job from the id of the
[run](glossary.md#run) and the id of the job. A job that fails has no job result, so the apply does not
read it.

A run can stop after jobs end and before their apply. A later run starts the apply
with these jobs. The [server](glossary.md#server) stores each entry of `jobs` in its [job
record](glossary.md#job-record) until the apply, see [records of a run](run-records.md). So a run that stops loses no
job that ended, also when a user changes the workflow before the next run.

### One job

For each [job](glossary.md#job), the [apply](glossary.md#apply) does four steps.

1. **Check.** The apply checks every [changeset](glossary.md#changeset) of the job. See "The [refusals](glossary.md#refusal)".
2. **List.** The apply writes each new [node](glossary.md#node) in the [list](glossary.md#list) of the node that holds it. The
   apply writes on that node only.
3. **Ledger.** The apply writes one [node line](glossary.md#node-line) for each new node, and then the [job line](glossary.md#job-line)
   of the job.
4. **Record.** The apply creates the [node record](glossary.md#node-record) of each new node from the changeset
   and the [job result](glossary.md#job-result). The [parent](glossary.md#parent) of the [record](glossary.md#record) is the `parent` of the changeset.

The apply replaces the [document](glossary.md#document) that holds a list in one operation, with every
change for one new node. So a job that reads the document during an apply reads the
list before the write or after it.

The apply writes nothing when a list or the [ledger](glossary.md#ledger) already holds what it writes. So the
apply can run again on the same job results, and the [dataset](glossary.md#dataset) does not change. The
second apply of a job of a [run](glossary.md#run) returns the same [node records](glossary.md#node-record) and the same [job line](glossary.md#job-line).

The job line is the last write of a job. So a job with a job line is an [applied job](glossary.md#applied-job),
and each of its nodes has a node line.

A 0.5 changeset has no type and no [Fractal trait](glossary.md#fractal-trait): the [role](glossary.md#role) fixes both. A label has the
type `label` and the role `label`.

### The refusals

The [apply](glossary.md#apply) refuses a [changeset](glossary.md#changeset) that fails a check. A [refusal](glossary.md#refusal) has one of six reasons.

| reason | the apply refuses the changeset when |
| --- | --- |
| `not_exact` | the [node](glossary.md#node) of an [exact output](glossary.md#exact-output) is not the node of `outputs`: the type, the [role](glossary.md#role), the name, the path, the node of `parent` or the [hash](glossary.md#hash) differs |
| `path_exists` | a node exists at the [node reference](glossary.md#node-reference) of the new node, or another [job](glossary.md#job) of the set names the same node reference |
| `foreign_absent` | the [output](glossary.md#output) is foreign, and the node is not on disk |
| `foreign_hash` | the output is foreign, and the [document](glossary.md#document) of the node holds another hash |
| `no_parent` | the node of `parent` does not exist, and no earlier changeset of the job creates it |
| `not_valid` | the node breaks a rule of the OME-Zarr version of the [dataset](glossary.md#dataset) |

An exact output has exactly one node. When an exact output has no changeset, the apply
writes one refusal with the reason `not_exact`, and the refusal names the node of
`outputs`. So the apply refuses an empty [task output](glossary.md#task-output) of a [task](glossary.md#task) with an exact output. An
empty task output of a task with no exact output is valid: the job gets a [job line](glossary.md#job-line) with
no node.

The [user](glossary.md#user) loses every node of a job when the apply refuses one of its changesets. The
job is not applied: the apply [lists](glossary.md#list) no node of the job and writes no line for it. The
[job record](glossary.md#job-record) of the job gets the state `refused`, see [records of a run](run-records.md). A
later [run](glossary.md#run) creates the job again. After a refusal, the apply continues with the next job.

The apply tests that a node exists with the ledger: a ledger entry with the state `data`
or `no_data` has the node reference. The dataset always exists.

A node of a job that exists passes the check `path_exists` when its ledger entry has the
[hash](glossary.md#hash) of the new node. The two are the same node, because the hash of a node holds its job. A
ledger entry with another hash is a refusal.

- **A node with no data.** The ledger entry has the state `no_data`. The job made the
  data again, see [clear](clear.md). The apply lists the node again, and writes a
  [state line](glossary.md#state-line) with `data` in place of the [node line](glossary.md#node-line).
- **A node with data.** The ledger entry has the state `data`. The apply writes only
  what a list or the ledger does not hold. An [auxiliary node](glossary.md#auxiliary-node) is always such a node.

A user can get wrong data in a node when two jobs name one node reference and run at
the same time. No list names the node, so the task of each job writes the data. The
apply refuses the two jobs when it reads them in one set. In two sets, the apply
accepts the first job and refuses the second job, and the node holds the data of the
second job. The apply does not repair the node. A [workflow](glossary.md#workflow) must give each new node
its own path, see [workflow](workflow.md).

A node of a [probe](glossary.md#probe) has other rules, see "The apply of a probe".

### A foreign node

The [task](glossary.md#task) of a foreign [output](glossary.md#output) writes no data. A person or another tool wrote the [node](glossary.md#node).
The [harness](glossary.md#harness) writes the [hash](glossary.md#hash) and the [provenance](glossary.md#provenance) in a [document](glossary.md#document) that holds no hash, and
changes no document that holds one. See [output](output.md).

The [apply](glossary.md#apply) checks that the node is on disk. The apply also reads the hash in the
document. A document with another hash belongs to another node, and the apply refuses
the [changeset](glossary.md#changeset). The [node record](glossary.md#node-record) and the [node line](glossary.md#node-line) of a [foreign node](glossary.md#foreign-node) have `foreign: true`. The
harness writes the same mark in the document of the node, see [changeset](changeset.md).

### The apply of a probe

A [scan](scan.md) [task](glossary.md#task) returns every [node](glossary.md#node) that it sees, each time. So the [apply](glossary.md#apply)
compares each node of a [probe](glossary.md#probe) with the [ledger](glossary.md#ledger), by [node reference](glossary.md#node-reference) and by hash.

- **A new node.** No [ledger entry](glossary.md#ledger-entry) has the node reference. The apply [lists](glossary.md#list) the node,
  writes its [node line](glossary.md#node-line) and creates its [node record](glossary.md#node-record).
- **The same node.** A ledger entry has the node reference and the [hash](glossary.md#hash). The apply
  writes nothing for the node.
- **A changed node.** A node of the list of the [scan](glossary.md#scan) has the node reference and another
  hash. The apply writes a [state line](glossary.md#state-line) with `gone` for the old node, and then the node
  line of the new node. The node record of the new node replaces the old node record.

A node with another hash that is not in the list of the scan is a [refusal](glossary.md#refusal), with the
reason `path_exists`.

The [job line](glossary.md#job-line) of the probe holds the hash of each node that the probe returned, also of
the same nodes. So the list of the scan can be read from the ledger. The apply computes
the [scan result](glossary.md#scan-result) of the probe: the new nodes, the changed nodes, the number of same
nodes, and the nodes of the list that the probe did not return.

A probe with one refusal is not applied, and the list of its scan does not change.

### The apply result

The [apply result](glossary.md#apply-result) has four lists.

```json
{
  "records": [
    {
      "path": "plate/A1/0_nuclei.zarr",
      "type": "multiscale",
      "name": "0_nuclei",
      "parent": {"path": "plate/A1"},
      "fractal": {"role": "label", "values": {}},
      "hash": "be5580162abc5aa9453870fad83ee04ec16369e0250c586389ca56dc5bb74963",
      "output": "label",
      "foreign": false,
      "state": "data",
      "provenance": {
        "scheme": 1,
        "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
        "parameters": {"label_name": "nuclei", "threshold": 0.5},
        "primary": {
          "name": "image",
          "node": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76",
          "path": "plate/A1/0.zarr"
        },
        "secondary": {
          "container": {
            "node": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563",
            "path": "plate/A1"
          }
        }
      },
      "job_mark": {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02"
      }
    }
  ],
  "jobs": [
    {
      "line": "job",
      "hash": "540e9f0a3ea937173eae79751fe8e564bdfb057c6bbfb4e90d2ec35a1a58309d",
      "job_mark": {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02"
      },
      "provenance": {
        "scheme": 1,
        "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
        "parameters": {"label_name": "nuclei", "threshold": 0.5},
        "primary": {
          "name": "image",
          "node": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76",
          "path": "plate/A1/0.zarr"
        },
        "secondary": {
          "container": {
            "node": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563",
            "path": "plate/A1"
          }
        }
      },
      "nodes": ["be5580162abc5aa9453870fad83ee04ec16369e0250c586389ca56dc5bb74963"]
    }
  ],
  "refused": [
    {
      "job": "77aa01c2-9b1d-4e5f-8a3c-6d2e0f1b4c7a",
      "node": {"path": "plate/A1/1_nuclei.zarr"},
      "reason": "path_exists",
      "text": "a node exists at plate/A1/1_nuclei.zarr"
    }
  ],
  "scans": []
}
```

- `records` holds the [node record](glossary.md#node-record) of each [node](glossary.md#node) of each [applied job](glossary.md#applied-job) of the apply input,
  also when the [apply](glossary.md#apply) wrote nothing for the node. For a probe, `records` holds each new
  node and each changed node. The
  [server](glossary.md#server) stores each one in place of the node record with the same [node reference](glossary.md#node-reference).
- `jobs` holds the [job line](glossary.md#job-line) of each [applied job](glossary.md#applied-job), as the [ledger](glossary.md#ledger) holds it. The server
  stores each one.
- `refused` holds one [refusal](glossary.md#refusal) for each [changeset](glossary.md#changeset) that failed a check. A refusal names
  the [job](glossary.md#job) by its id and the new node, with the reason and a text for a [user](glossary.md#user).
- `scans` holds the [scan result](glossary.md#scan-result) of each applied probe.

The apply result has no absolute folder.

### OME-Zarr 0.5

0.5 [lists](glossary.md#list) each [role](glossary.md#role) in its own way, so the [apply](glossary.md#apply) has one rule for each type of
[changeset](glossary.md#changeset). The list of rules is closed. A rule fixes three facts: the [node](glossary.md#node) that the new
node goes inside, the folder of the new node, and what its [document](glossary.md#document) must have under
`ome`. A changeset that breaks its rule has the reason `not_valid`.

| type | goes inside | folder | the document has |
| --- | --- | --- | --- |
| `add_plate` | the [dataset](glossary.md#dataset) | free, and inside no node | `plate` |
| `add_well` | a plate | `<plate>/<row>/<column>` | `well` |
| `add_image` | a well | `<well>/<name>` | `multiscales`, and no `image-label` |
| `add_image` | the dataset | free, and inside no node | `multiscales`, and no `image-label` |
| `add_label` | an image | `<image>/labels/<name>` | `image-label` |
| `add_table` | an image, a well or a plate | `<node>/tables/<name>` | nothing of 0.5 |

Each rule writes in one list.

- **A plate, or an image at the root.** The apply adds an [entry](glossary.md#entry) to `nodes` in
  `fractal_dataset.json`.
- **A well.** The name of a well is `<row>/<column>`, for example `B/3`. The apply adds
  the row to `rows` and the column to `columns` of the plate when they are absent, at
  the end. Then the apply adds the well to `wells`, with `rowIndex` and `columnIndex`:
  the positions of the row and of the column in the two lists, from 0.
- **An image in a well.** When the changeset has the free value `acquisition`, the apply
  first adds `{"id": <acquisition>}` to `acquisitions` of the plate, when no entry has
  that id. Then the apply adds the image to `images` in the metadata of the well, and
  the entry gets the free value. Only this rule writes two documents, and with this
  order the well never names an acquisition that the plate lacks.
- **A label.** The list of the labels of an image is the group `<image>/labels`. The
  apply creates that group for the first label, with the name of the label in it.
- **A table.** 0.5 defines no table. The apply lists a table in the group
  `<node>/tables`, in the attribute `tables`, as Fractal v2 does. The apply creates
  that group for the first table, with the name of the table in it. A 0.5 reader
  ignores the group.

```
plate.zarr/zarr.json       "rows": [{"name": "A"}, {"name": "B"}],
                           "columns": [{"name": "1"}, {"name": "3"}],
                           "wells": [{"path": "B/3", "rowIndex": 1, "columnIndex": 1}],
                           "acquisitions": [{"id": 0}]
plate.zarr/B/3/zarr.json   "images": [{"path": "0", "acquisition": 0}]
```

The apply, and not the [task](glossary.md#task), writes each list, because two [jobs](glossary.md#job) can each add a node to
one list. So a task writes the metadata of a plate with no well, and the metadata of a
well with no image.

The JSON Schema of 0.5 requires one well in a plate and one image in a well. The apply
writes no entry for a node that does not exist. So a plate with no well and a well with
no image are not valid 0.5. A dataset is in this state after the [probe](glossary.md#probe) of a
[converter](converter.md) and before the [run](glossary.md#run) that creates the images.

### OME-Zarr 1.x

[1.x](glossary.md#1x) [lists](glossary.md#list) every [node](glossary.md#node) in the same way, so the [apply](glossary.md#apply) has one rule for every [changeset](glossary.md#changeset). The
new node can go inside any [collection](glossary.md#collection) of the [dataset](glossary.md#dataset). The [document](glossary.md#document) of the new node must
have the id and the type that the changeset states, or the changeset has the reason
`not_valid`.

The apply adds one [entry](glossary.md#entry) to the `nodes` of the collection. The [path](glossary.md#path) of the entry is
relative to the folder of the collection. A list names a node when an entry has the
path of the node.

```json
{
  "type": "multiscale",
  "id": "9d64ac2c-9a8c-4208-8b61-ca8921561ba2",
  "name": "0_nuclei",
  "path": {"type": "zarr", "format": "relative", "href": "0_nuclei.zarr"}
}
```

## Examples

A test checks each example of the [apply input](glossary.md#apply-input) and of the [apply result](glossary.md#apply-result) against its
model.

```
uv run pytest tests/test_documents.py
```

[`mock/examples/apply_05.py`](../mock/examples/apply_05.py) and
[`mock/examples/apply_1x.py`](../mock/examples/apply_1x.py) apply three [jobs](glossary.md#job) in each
OME-Zarr version: one job is applied, one has a [refusal](glossary.md#refusal) with the reason `not_exact`,
and one failed. The [apply](glossary.md#apply) of the mock has one 0.5 rule, for a label, and no [foreign
node](glossary.md#foreign-node) and no [probe](glossary.md#probe).

```
uv run python -m mock.examples.apply_05
uv run python -m mock.examples.apply_1x
```
