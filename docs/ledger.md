# Ledger

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/ledger/common.py) | every version | `LedgerLine`, `JobLine`, `NodeLine`, `StateLine`, `State` | [`ledger-line`](../schemas/ledger-line.schema.json) |

A ledger line holds the provenance and the job mark of the [changeset](changeset.md)
chapter, and the fields of a node record of the [node](node.md) chapter.

## Purpose

Two kinds of node have no document on disk. An auxiliary node has no folder. A node of
a temporary step has a node record and no data, after the framework removes the data
(W8). The dataset on disk must hold these nodes too, so that the node records can be
built again from the disk.

This chapter defines the ledger, the ledger line and the states of a ledger entry.

The implementer of a system task implements this chapter. The implementer of the engine
follows the section "The states".

## Mechanism

### The file

The ledger is one file of Fractal in the dataset:

```
fractal/ledger.jsonl
```

The file is JSON Lines: each line of the file is one JSON document, a ledger line. The
field `line` says which kind the ledger line is: `job`, `node` or `state`. The examples
of this page show each ledger line on several lines of text.

### The job line

A job line states that a job was applied. This is the job line of one job of `segment`:

```json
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
```

- `hash` is the hash of the job, which is the hash of the provenance.
- `nodes` holds the hash of each node that the job created.
- Only a job line holds a provenance and a job mark. Every node of a job has the same
  provenance, so the ledger holds the provenance one time.

A job with the same hash can run again, for example to create the data of a node again.
Then the ledger gets a new job line with the same hash and the new job mark. The last
job line of a hash is the job.

### The node line

A node line starts the ledger entry of one node. This is the node line of the label of
that job:

```json
{
  "line": "node",
  "hash": "c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708",
  "state": "data",
  "job": "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
  "output": "label",
  "key": null,
  "path": "plate/A1/0_nuclei.zarr",
  "type": "multiscale",
  "name": "0_nuclei",
  "parent": {"path": "plate/A1"},
  "fractal": {"role": "label", "values": {}}
}
```

A node line holds what the node record holds, except the provenance and the job mark.
The field `job` is the hash of the job that created the node. The job line with this
hash holds the provenance and the job mark of the node.

The node line of an auxiliary node also holds the id and the value of the node. This is
the node line of a unit:

```json
{
  "line": "node",
  "hash": "9d38e162a9f3e0a9296526b34fcc111ff78b6fab93af2a4993cf3f4c2d6e0bf2",
  "state": "data",
  "job": "9b1b1613429d71ef6ed6612e0f12965c478ed70f7f3af4c64cedef09d84549a8",
  "output": "unit",
  "key": "0",
  "path": "plate/B3",
  "id": "unit/0",
  "type": "auxiliary",
  "name": "0",
  "parent": {"path": "plate/B3"},
  "fractal": {"role": "unit", "values": {}},
  "value": {"files": "/raw/scan1/B3_f0", "stamp": "2026-11-30T10:12:00"}
}
```

### The states

A ledger entry is the lines of one node hash: a node line, and the state lines after
it. A ledger entry has one of three states.

| state | the node |
| --- | --- |
| `data` | has its node record and its data |
| `no_data` | has its node record, and the framework removed its data |
| `gone` | is deleted |

A state line gives a ledger entry a new state:

```json
{
  "line": "state",
  "hash": "c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708",
  "state": "no_data"
}
```

The last line of a node hash gives the state of its ledger entry.

- A new node starts with a node line and the state `data`.
- The ledger entry changes to `no_data` when the framework removes the data of the
  node. The node record stays, so the node exists.
- The ledger entry changes to `data` again when a job creates the data again.
- The ledger entry changes to `gone` when a delete removes the node.
- An auxiliary node has no data to remove. Its ledger entry has the state `data` until
  it is `gone`.

A ledger entry ends at `gone`. A reader uses no line of a ledger entry that is `gone`.
When a job creates a node with the same hash again, the node starts with a new node
line.

### Who writes the ledger

Only a system task that changes the dataset writes the ledger. The server permits one
such system task at a time for a dataset, so the ledger has one writer. A task, the
harness and the server do not write the ledger.

- The apply writes the node line of each new node and the job line of each job.
- The system task that removes the data of a node writes the state `no_data`.
- The delete writes the state `gone`.

A writer adds each new line at the end of the file, and changes no line of the file.

A writer writes the state line of a node before it removes the data of the node. After
the data is removed, only the ledger holds the node record of the node.

A writer can write the file again without the lines of the ledger entries that are
`gone`. The writer writes a new file, and then replaces the ledger with it in one
rename.

A writer that stops can leave a last line that is not a full JSON document. A reader
ignores such a last line.

### What the sync reads

The [sync](sync.md) builds the node record of a node with a document from the
document. For such a node, the document is right and the ledger is not read.

The sync builds the node record of an auxiliary node, and of a node in the state
`no_data`, from its node line and its job line. No document holds such a node. The sync
returns this node record only when the sync returns the node record of the parent.

For example, a user removes the folder of a well without Fractal. The sync names the
well as missing, and returns no node record for the units of the well.

When a dataset has lost its ledger, the sync returns only the nodes with a document.
The next run creates the other nodes again, with the same hashes.

## Witness

The examples of the ledger lines are the witness. A test checks each example against
the `LedgerLine` model. The mock has no ledger.

```
uv run pytest tests/test_documents.py
```
