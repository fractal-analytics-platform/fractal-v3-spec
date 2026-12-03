# Apply changesets

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/apply/common.py) | every version | `ApplyInput`, `JobToApply` | [`apply-input`](../schemas/apply-input.schema.json) |
| | | `ApplyResult`, `Refusal` | [`apply-result`](../schemas/apply-result.schema.json) |

The apply reads the job results of the [changeset](changeset.md) chapter, writes the
lines of the [ledger](ledger.md) and creates the node records of the [node](node.md)
chapter.

## Purpose

A task only reports a new node in a changeset (T2). A new node must be part of the
dataset before a later job can select it. The apply does what the changeset states.

This chapter defines the system task apply changesets, named the apply for short, with
the apply input, the refusals and the apply result. The apply is a system task: a job of
the framework that runs where the dataset is.

The implementer of the apply implements this chapter.

## Mechanism

### The apply input

The apply runs on the job results of a set of jobs, after every job of the set has
ended. Only one apply runs at a time for a dataset, and a task writes no list. So only
one writer changes the lists and the ledger.

The apply receives one document, the apply input:

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"},
  "jobs": [
    {
      "job": {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
        "hash": "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
        "step": "segment",
        "ome_zarr_version": "1.0",
        "dataset": "/data/screen",
        "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
        "command": "segment",
        "exact": ["label"],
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
          "inside": {"path": "plate/A1"},
          "hash": "c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708"
        }
      },
      "foreign": []
    }
  ]
}
```

- `dataset` is the dataset record.
- `job` is the job as the engine created it, or the job of a probe.
- `outputs` holds the node of each exact output of the job, as the
  [prediction](output.md) states it.
- `foreign` names each output of the task that has the mark `foreign`.

The apply input holds no node record. The apply reads the job results, the documents of
the nodes and the ledger. The apply finds the job result of a job from the id of the
run and the id of the job. A job that fails has no job result, so the apply does not
read it.

A run can stop after the jobs of a set end and before the apply of the set. A later run
starts the apply with these jobs. Each job holds the id of its run, so a run that stops
loses no job that ended.

### One job

For each job, the apply does four steps.

1. **Check.** The apply checks every changeset of the job. See "The refusals".
2. **List.** The apply writes each new node in the list of the node that holds it. The
   apply writes on that node only.
3. **Ledger.** The apply writes one node line for each new node, and then the job line
   of the job.
4. **Record.** The apply creates the node record of each new node from the changeset
   and the job result. The parent is the node of `inside`.

The apply writes nothing when a list or the ledger already holds what it writes. So the
apply can run again on the same job results, and the dataset does not change.

The job line is the last write of a job. So a job with a job line is an applied job,
and each of its nodes has a node line.

A 0.5 changeset has no type and no Fractal trait: the role fixes both. A label has the
type `label` and the role `label`.

### The refusals

The apply refuses a changeset that fails a check. A refusal has one of six reasons.

| reason | the apply refuses the changeset when |
| --- | --- |
| `not_exact` | the node of an exact output is not the node of `outputs`: the type, the role, the name, the path, the node of `inside` or the hash differs |
| `path_exists` | a node exists at the node reference of the new node, or another job of the set names the same node reference |
| `foreign_absent` | the output is foreign, and the node is not on disk |
| `foreign_hash` | the output is foreign, and the document of the node holds another hash |
| `no_inside` | the node of `inside` does not exist, and no earlier changeset of the job creates it |
| `not_valid` | the node breaks a rule of the OME-Zarr version of the dataset |

An exact output has exactly one node. When an exact output has no changeset, the apply
writes one refusal with the reason `not_exact`, and the refusal names the node of
`outputs`. So the apply refuses an empty task output of a task with an exact output. An
empty task output of a task with no exact output is valid: the job gets a job line with
no node.

The user loses every node of a job when the apply refuses one of its changesets. The
job is not applied: the apply lists no node of the job and writes no line for it. A
later run creates the job again. After a refusal, the apply continues with the next job.

Two rules make a node that exists pass the check `path_exists`:

- **A node with no data.** The ledger entry of the node has the same hash and the state
  `no_data`. The job made the data again, see [clear](clear.md). The apply lists the
  node again, and writes a state line with `data` in place of the node line.
- **A node of a probe.** See "The apply of a probe".

### A foreign node

The task of a foreign output writes no data. A person or another tool wrote the node.
The harness writes the hash and the provenance in a document that holds no hash, and
changes no document that holds one. See [output](output.md).

The apply checks that the node is on disk. The apply also reads the hash in the
document. A document with another hash belongs to another node, and the apply refuses
the changeset. The node record and the node line of a foreign node have `foreign: true`.

### The apply of a probe

A [scan](scan.md) task returns every node that it sees, each time. So the apply
compares each node of a probe with the ledger, by node reference and by hash.

- **A new node.** No ledger entry has the node reference. The apply lists the node,
  writes its node line and creates its node record.
- **The same node.** A ledger entry has the node reference and the hash. The apply
  writes nothing for the node.
- **A changed node.** A node of the list of the scan has the node reference and another
  hash. The apply writes a state line with `gone` for the old node, and then the node
  line of the new node. The node record of the new node replaces the old node record.

A node with another hash that is not in the list of the scan is a refusal, with the
reason `path_exists`.

The job line of the probe holds the hash of each node that the probe returned, also of
the same nodes. So the list of the scan can be read from the ledger. The apply computes
the scan result of the probe: the new nodes, the changed nodes, the number of same
nodes, and the nodes of the list that the probe did not return.

A probe with one refusal is not applied, and the list of its scan does not change.

### The apply result

The apply result has four lists.

```json
{
  "records": [
    {
      "path": "plate/A1/0_nuclei.zarr",
      "type": "multiscale",
      "name": "0_nuclei",
      "parent": {"path": "plate/A1"},
      "fractal": {"role": "label", "values": {}},
      "hash": "c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708",
      "output": "label",
      "key": null,
      "foreign": false,
      "state": "data",
      "provenance": {
        "scheme": 1,
        "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
        "parameters": {"label_name": "nuclei", "threshold": 0.5},
        "primary": {
          "name": "image",
          "node": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
        },
        "secondary": {
          "container": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"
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
      "hash": "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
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
          "node": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
        },
        "secondary": {
          "container": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"
        }
      },
      "nodes": ["c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708"]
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

- `records` holds the node record of each node that the apply listed or changed. The
  server stores each one in place of the node record with the same node reference.
- `jobs` holds the job line of each applied job, as the ledger holds it. The server
  stores each one.
- `refused` holds one refusal for each changeset that failed a check. A refusal names
  the job by its id and the new node, with the reason and a text for a user.
- `scans` holds the scan result of each applied probe.

The apply result has no absolute folder.

### OME-Zarr 0.5

0.5 lists each role in its own way, so the apply has one rule for each type of
changeset. The list of rules is closed. A rule fixes three facts: the node that the new
node goes inside, the folder of the new node, and what its document must have under
`ome`. A changeset that breaks its rule has the reason `not_valid`.

| type | goes inside | folder | the document has |
| --- | --- | --- | --- |
| `add_plate` | the dataset | free, and inside no node | `plate` |
| `add_well` | a plate | `<plate>/<row>/<column>` | `well` |
| `add_image` | a well | `<well>/<name>` | `multiscales`, and no `image-label` |
| `add_image` | the dataset | free, and inside no node | `multiscales`, and no `image-label` |
| `add_label` | an image | `<image>/labels/<name>` | `image-label` |
| `add_table` | an image, a well or a plate | `<node>/tables/<name>` | nothing of 0.5 |

Each rule writes in one list.

- **A plate, or an image at the root.** The apply adds an entry to `nodes` in
  `fractal_dataset.json`.
- **A well.** The name of a well is `<row>/<column>`, for example `B/3`. The apply adds
  the row to `rows` and the column to `columns` of the plate when they are absent, at
  the end. Then the apply adds the well to `wells`, with `rowIndex` and `columnIndex`:
  the positions of the row and of the column in the two lists, from 0.
- **An image in a well.** The apply adds the image to `images` in the metadata of the
  well. When the changeset has the free value `acquisition`, the entry gets it. The
  apply then adds `{"id": <acquisition>}` to `acquisitions` of the plate when no entry
  has that id.
- **A label.** The list of the labels of an image is the group `<image>/labels`. The
  apply creates that group for the first label and adds the name of the label to it.
- **A table.** 0.5 defines no table. The apply lists a table in the group
  `<node>/tables`, in the attribute `tables`, as Fractal v2 does. A 0.5 reader ignores
  the group.

```
plate.zarr/zarr.json       "rows": [{"name": "A"}, {"name": "B"}],
                           "columns": [{"name": "1"}, {"name": "3"}],
                           "wells": [{"path": "B/3", "rowIndex": 1, "columnIndex": 1}],
                           "acquisitions": [{"id": 0}]
plate.zarr/B/3/zarr.json   "images": [{"path": "0", "acquisition": 0}]
```

The apply, and not the task, writes each list, because two jobs can each add a node to
one list. So a task writes the metadata of a plate with no well, and the metadata of a
well with no image.

The JSON Schema of 0.5 requires one well in a plate and one image in a well. The apply
writes no entry for a node that does not exist. So a plate with no well and a well with
no image are not valid 0.5. A dataset is in this state after the probe of a
[converter](converter.md) and before the run that creates the images.

### OME-Zarr 1.x

1.x lists every node in the same way, so the apply has one rule for every changeset. The
new node can go inside any collection of the dataset. The document of the new node must
have the id and the type that the changeset states, or the changeset has the reason
`not_valid`.

The apply adds one entry to the `nodes` of the collection. The path of the entry is
relative to the folder of the collection. A list names a node when an entry has the
path of the node.

```json
{
  "type": "multiscale",
  "id": "9d64ac2c-9a8c-4208-8b61-ca8921561ba2",
  "name": "nuclei",
  "path": {"type": "zarr", "format": "relative", "href": "0_nuclei.zarr"}
}
```

## Witness

The examples of the apply input and of the apply result are the witness. A test checks
each one against its model.

```
uv run pytest tests/test_documents.py
```

[`mock/witnesses/apply_05.py`](../mock/witnesses/apply_05.py) and
[`mock/witnesses/apply_1x.py`](../mock/witnesses/apply_1x.py) apply three jobs in each
OME-Zarr version: one job is applied, one has a refusal with the reason `not_exact`,
and one failed. The apply of the mock has one 0.5 rule, for a label, and no foreign
node and no probe.

```
uv run python -m mock.witnesses.apply_05
uv run python -m mock.witnesses.apply_1x
```
