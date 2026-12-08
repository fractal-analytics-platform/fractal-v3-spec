# Ledger

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/ledger/common.py) | every version | `LedgerLine`, `JobLine`, `NodeLine`, `StateLine`, `EntryState` | [`ledger-line`](../schemas/ledger-line.schema.json) |

A [ledger line](glossary.md#ledger-line) holds the [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark) of the [changeset](changeset.md)
[chapter](glossary.md#chapter), and the fields of a [node record](glossary.md#node-record) of the [node](node.md) chapter.

## Purpose

Two kinds of [node](glossary.md#node) have no [document](glossary.md#document) on disk. An [auxiliary node](glossary.md#auxiliary-node) has no folder. A node of
a [temporary step](glossary.md#temporary-step) has a [node record](glossary.md#node-record) and no data, after the [framework](glossary.md#framework) removes the data
(W8). The [dataset](glossary.md#dataset) on disk must hold these nodes too, so that the node records can be
built again from the disk.

This [chapter](glossary.md#chapter) defines the [ledger](glossary.md#ledger), the [ledger line](glossary.md#ledger-line) and the [states of a ledger entry](glossary.md#state-of-a-ledger-entry).

The implementer of a [system task](glossary.md#system-task) implements this chapter. The implementer of the [engine](glossary.md#engine)
follows the section "The states".

## Mechanism

### The file

The [ledger](glossary.md#ledger) is one file of Fractal in the [dataset](glossary.md#dataset):

```
fractal/ledger.jsonl
```

The file is JSON Lines: each line of the file is one JSON [document](glossary.md#document), a [ledger line](glossary.md#ledger-line). The
field `line` says which kind the ledger line is: `job`, `node` or `state`. The [examples](glossary.md#examples)
of this page show each ledger line on several lines of text.

### The job line

A [job line](glossary.md#job-line) states that a [job](glossary.md#job) was applied. This is the job line of one job of `segment`:

```json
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
  "nodes": ["ee4848049690995f461ed21488ba7b74c4917d69bd024bc4679d2737431a1912"]
}
```

- `hash` is the [hash](glossary.md#hash) of the job, which is the hash of the [provenance](glossary.md#provenance).
- `nodes` holds the hash of each [node](glossary.md#node) that the job created. It is empty when the job
  created no node, and the job line then is the only record of the job. Such a job line
  ends when the [ledger entry](glossary.md#ledger-entry) of a node that its provenance names is `gone`.
- Only a job line holds a provenance and a [job mark](glossary.md#job-mark). Every node of a job has the same
  provenance, so the [ledger](glossary.md#ledger) holds the provenance one time.

A job with the same hash can run again, for example to create the [data of a node](glossary.md#data-of-a-node) again.
Then the ledger gets a new job line with the same hash and the new job mark. The last
job line of a hash is the job.

### The job line of a probe

A [probe](glossary.md#probe) of a [scan](scan.md) has a [job line](glossary.md#job-line) too. Its [provenance](glossary.md#provenance) is the provenance of a
probe, which names the [scan](glossary.md#scan):

```json
{
  "line": "job",
  "hash": "d6db314eb38272855f3910db234c58c11a7b912d7c345ff2532abb17d1c512e5",
  "job_mark": {
    "run": "5e0c7d1a-2b3f-4c8e-9a6d-7f1e2d3c4b5a",
    "job": "a4c1e8b2-6d7f-4e0a-8b9c-3d2e1f0a9b8c"
  },
  "provenance": {
    "scheme": 1,
    "scan": "convert_init",
    "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
    "parameters": {"raw_path": "/raw/scan1", "plate_name": "plate"}
  },
  "nodes": [
    "3a00f74c1db793df0489d915ff93277ec5753b133f58e1d21075b211bdfa5e63",
    "c408c0ac47b3bab7e3772bebc29492eeb77a85bf79e8137f5bda7a5f243e1966",
    "9d38e162a9f3e0a9296526b34fcc111ff78b6fab93af2a4993cf3f4c2d6e0bf2"
  ]
}
```

`nodes` holds the [hash](glossary.md#hash) of each [node](glossary.md#node) that the probe returned: here a plate, a well and
a [unit](glossary.md#unit). It also holds the hash of a node that an earlier probe returned before, and it
can be empty.

The [ledger](glossary.md#ledger) stores the [list](glossary.md#list-of-a-scan) of each scan with these job lines:

- **The list of a scan.** A node is in the [list](glossary.md#list-of-a-scan) when `nodes` of a job line of the scan
  holds its hash, and its [ledger entry](glossary.md#ledger-entry) is not `gone`.
- **The last probe.** The last job line that names a scan is the last probe of the
  scan. The [server](glossary.md#server) compares its [scan task](glossary.md#scan-task) and its [parameters](glossary.md#parameter) with the scan of the
  [workflow](glossary.md#workflow).
- **A node that the last probe did not see.** The node is in the [list](glossary.md#list-of-a-scan), and `nodes` of
  the last job line of the scan does not hold its hash.

### The node line

A [node line](glossary.md#node-line) starts the [ledger entry](glossary.md#ledger-entry) of one [node](glossary.md#node). This is the node line of the label of
that [job](glossary.md#job):

```json
{
  "line": "node",
  "hash": "ee4848049690995f461ed21488ba7b74c4917d69bd024bc4679d2737431a1912",
  "state": "data",
  "job_hash": "540e9f0a3ea937173eae79751fe8e564bdfb057c6bbfb4e90d2ec35a1a58309d",
  "output": "label",
  "key": null,
  "path": "plate/A1/0_nuclei.zarr",
  "type": "multiscale",
  "name": "0_nuclei",
  "parent": {"path": "plate/A1"},
  "fractal": {"role": "label", "values": {}}
}
```

A node line holds what the [node record](glossary.md#node-record) holds, except the [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark).
The node line of a [foreign node](glossary.md#foreign-node) has `foreign: true`.
The field `job_hash` is the [hash](glossary.md#hash) of the job that created the node. The [job line](glossary.md#job-line) with this
hash holds the provenance and the job mark of the node.

The node line of an [auxiliary node](glossary.md#auxiliary-node) also holds the id and the value of the node. This is
the node line of the [unit](glossary.md#unit) of that [probe](glossary.md#probe). Its field `job_hash` is the hash of the first probe
that returned the unit:

```json
{
  "line": "node",
  "hash": "9d38e162a9f3e0a9296526b34fcc111ff78b6fab93af2a4993cf3f4c2d6e0bf2",
  "state": "data",
  "job_hash": "d6db314eb38272855f3910db234c58c11a7b912d7c345ff2532abb17d1c512e5",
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

A [ledger entry](glossary.md#ledger-entry) is the lines of one [node](glossary.md#node) hash: a [node line](glossary.md#node-line), and the [state lines](glossary.md#state-line) after
it. A ledger entry has one of three states.

| state | the node |
| --- | --- |
| `data` | has its [node record](glossary.md#node-record) and its data |
| `no_data` | has its node record, and the [clear](clear.md) removed its data |
| `gone` | is deleted |

A state line gives a ledger entry a new state:

```json
{
  "line": "state",
  "hash": "ee4848049690995f461ed21488ba7b74c4917d69bd024bc4679d2737431a1912",
  "state": "no_data"
}
```

The last line of a node hash gives the state of its ledger entry.

- A new node starts with a node line and the state `data`.
- The ledger entry changes to `no_data` when the [clear](glossary.md#clear) removes the data of the node.
  The node record stays, so the node exists.
- The ledger entry changes to `data` again when a [job](glossary.md#job) creates the data again.
- The ledger entry changes to `gone` when a [delete](glossary.md#delete) removes the node, or when a [probe](glossary.md#probe)
  returns the node with another [hash](glossary.md#hash).
- An [auxiliary node](glossary.md#auxiliary-node) has no data to remove. Its ledger entry has the state `data` until
  it is `gone`.

A ledger entry ends at `gone`. A reader uses no line of a ledger entry that is `gone`.
When a job creates a node with the same hash again, the node starts with a new node
line.

### Who writes the ledger

Only a [system task](glossary.md#system-task) that changes the [dataset](glossary.md#dataset) writes the [ledger](glossary.md#ledger). The [server](glossary.md#server) permits one
such system task at a time for a dataset, so the ledger has one writer. A [task](glossary.md#task), the
[harness](glossary.md#harness) and the server do not write the ledger.

- The [apply](apply.md) writes the [node line](glossary.md#node-line) of each new [node](glossary.md#node), and then the [job line](glossary.md#job-line)
  of the [job](glossary.md#job). It writes the state `data` for a node whose data a job made again, and
  the state `gone` for the old node of a changed node of a [probe](glossary.md#probe).
- The [clear](clear.md) writes the state `no_data`.
- The [delete](delete.md) writes the state `gone`.
- The [sync](sync.md) writes the node line and the job line of a node that has a
  [document](glossary.md#document) and no [ledger entry](glossary.md#ledger-entry).

A writer adds each new line at the end of the file, and changes no line of the file.
The one exception is a last line that is not a full JSON document, see below.

The [delete](delete.md) and the [clear](clear.md) write the [state line](glossary.md#state-line) of a node before they
change a [list](glossary.md#list) or remove a folder. After the data is removed, only the ledger holds the
[node record](glossary.md#node-record) of the node.

The [apply](apply.md) writes in the other order: the list first, then the node lines, and
the job line last. So a job with a job line has each of its nodes in a list.

A writer can write the file again without the lines of the ledger entries that are
`gone`, and without each job line with no node that ended. The writer writes a new file, and then replaces the ledger with it in one
rename.

A writer that stops can leave a last line that is not a full JSON document. A reader
ignores such a last line. A writer removes such a last line before it writes a new line.

### What the sync reads

The [sync](sync.md) builds the [node record](glossary.md#node-record) of a [node](glossary.md#node) with a [document](glossary.md#document) from the
document. For such a node, the document is right and the [ledger](glossary.md#ledger) is not read.

The [sync](glossary.md#sync) builds the node record of an [auxiliary node](glossary.md#auxiliary-node), and of a node in the state
`no_data`, from its [node line](glossary.md#node-line) and its [job line](glossary.md#job-line). No document holds such a node. The sync
returns this node record only when the sync returns the node record of the [parent](glossary.md#parent).

The sync also returns the job line of each [applied job](glossary.md#applied-job), and the [list](glossary.md#list-of-a-scan) and the last
[probe](glossary.md#probe) of each [scan](glossary.md#scan). See [sync](sync.md), also for a [dataset](glossary.md#dataset) that lost its ledger.

## Examples

A test checks each example of a [ledger line](glossary.md#ledger-line) against the `LedgerLine` model. The
example scripts of the [apply](apply.md) and of the [delete](delete.md) write the three
kinds of line.

```
uv run pytest tests/test_documents.py
```
