# Sync

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/sync/common.py) | every version | `SyncInput` | [`sync-input`](../schemas/sync-input.schema.json) |
| | | `SyncResult`, `ScanList` | [`sync-result`](../schemas/sync-result.schema.json) |

The [sync](glossary.md#sync) returns the [node records](glossary.md#node-record) of the [node](node.md) [chapter](glossary.md#chapter) and the [job lines](glossary.md#job-line) of
the [ledger](ledger.md) chapter.

## Purpose

The disk is authoritative for the [nodes](glossary.md#node) (principle 5). The [server](glossary.md#server) can build its [records](glossary.md#record)
of a [dataset](glossary.md#dataset) again from the disk. A [user](glossary.md#user) can change the disk without Fractal, or move
the dataset to another server.

This [chapter](glossary.md#chapter) defines the [system task](glossary.md#system-task) sync, the sync input and the [sync result](glossary.md#sync-result). The [sync](glossary.md#sync)
reads the dataset on disk and returns what the server stores about the dataset.

The implementer of the sync implements this chapter.

A design goal of the developers is a sync that also repairs the dataset after a failure.
That sync keeps each node that it can prove complete and removes the rest, and it shows a
[preview](glossary.md#preview) before it removes a node. This chapter does not define it.

## Mechanism

### The sync input

The [sync](glossary.md#sync) receives one [document](glossary.md#document), the sync input. It holds the [dataset record](glossary.md#dataset-record).

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"}
}
```

The [server](glossary.md#server) refuses a sync while a [run record](glossary.md#run-record) of the [dataset](glossary.md#dataset) is `active`, or while a
[probe](glossary.md#probe) or another [system task](glossary.md#system-task) runs on the dataset. So no [job](glossary.md#job) writes while the sync
reads.

### What the sync reads

The [sync](glossary.md#sync) starts at the [document](glossary.md#document) of the [dataset](glossary.md#dataset) and follows the [lists](glossary.md#list), from each [node](glossary.md#node) to
the nodes that it lists. The sync reads the document of each listed node.

- **A node with a provenance.** The sync returns its [node record](glossary.md#node-record), from the document. The
  document holds the mark `foreign` of a foreign node.
  For such a node, the document is right and the [ledger](glossary.md#ledger) is not read.
- **A listed node with no provenance.** No [job](glossary.md#job) created the node, and the [framework](glossary.md#framework) does
  not know it. The sync returns no node record for the node and does not read inside
  the node. A native list of 0.5 can name such a node.
- **A listed node with no document.** A [user](glossary.md#user) removed the folder without Fractal. The
  sync names the node as `missing`.

The sync also searches for a document that no list names. Such data is unlisted: a job
that failed left it, or a [delete](glossary.md#delete) that stopped, or another tool wrote it. The sync names
each folder of [unlisted data](glossary.md#unlisted-data).

Then the sync reads the [ledger](ledger.md). Two kinds of node have no document:

- **An auxiliary node.** The sync returns its node record from its [node line](glossary.md#node-line) and its
  [job line](glossary.md#job-line).
- **A node with no data.** The sync returns its node record in the same way, with the
  state `no_data`. See [clear](clear.md).

The sync returns such a node record only when it returns the node record of the [parent](glossary.md#parent).
For example, a user removes the folder of a well without Fractal. The sync names the
well as missing, and returns no node record for the [units](glossary.md#unit) of the well.

### The applied jobs and the scans

The [sync](glossary.md#sync) returns two more lists from the [ledger](glossary.md#ledger).

- **The applied jobs.** The sync returns the last [job line](glossary.md#job-line) of each [job](glossary.md#job) whose [nodes](glossary.md#node) all
  have a [node record](glossary.md#node-record) in the [sync result](glossary.md#sync-result). It also returns the job line of a job with no
  node, when each node that its [provenance](glossary.md#provenance) names has a node record.
- **The scans.** For each [scan](glossary.md#scan) that a job line names, the sync returns the job line of
  the last [probe](glossary.md#probe) and the [hashes](glossary.md#hash) of the [list](glossary.md#list-of-a-scan) of the scan. See [scan](scan.md).

With these lists, the [engine](glossary.md#engine) creates no job that is applied, and the [server](glossary.md#server) knows if a
scan has probed.

### What the sync writes

The [sync](glossary.md#sync) writes two files.

- **The document of the dataset.** When the folder has no [document](glossary.md#document) of the [dataset](glossary.md#dataset), the
  sync writes the document, with the name and the OME-Zarr version of the [dataset
  record](glossary.md#dataset-record). So a new dataset exists before any [job](glossary.md#job).
- **The ledger.** For each [node](glossary.md#node) with a document and no [ledger entry](glossary.md#ledger-entry), the sync writes
  the [node line](glossary.md#node-line) and, when the [ledger](glossary.md#ledger) does not hold it, the [job line](glossary.md#job-line). The document holds
  the [hash](glossary.md#hash), the [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark) of the node.

The sync writes the ledger before it returns. So the [sync result](glossary.md#sync-result) and the ledger agree.
The sync changes no other file. The sync [lists](glossary.md#list) nothing and removes nothing.

### The sync result

```json
{
  "records": [
    {
      "path": ".",
      "type": "collection",
      "name": "screen",
      "hash": "76136dee758e894146c620e9cc38a53313bc470daacca979fd856e2f905bc3e1"
    },
    {
      "path": "plate/B3",
      "id": "unit/0",
      "type": "auxiliary",
      "name": "0",
      "parent": {"path": "plate/B3"},
      "fractal": {"role": "unit", "values": {}},
      "hash": "9d38e162a9f3e0a9296526b34fcc111ff78b6fab93af2a4993cf3f4c2d6e0bf2",
      "output": "unit",
      "key": "0",
      "value": {"files": "/raw/scan1/B3_f0", "stamp": "2026-11-30T10:12:00"},
      "provenance": {
        "scheme": 1,
        "scan": "convert_init",
        "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
        "parameters": {"raw_path": "/raw/scan1", "plate_name": "plate"}
      },
      "job_mark": {
        "run": "5e0c7d1a-2b3f-4c8e-9a6d-7f1e2d3c4b5a",
        "job": "a4c1e8b2-6d7f-4e0a-8b9c-3d2e1f0a9b8c"
      }
    }
  ],
  "jobs": [],
  "scans": [
    {
      "scan": "convert_init",
      "probe": {
        "line": "job",
        "hash": "d6db314eb38272855f3910db234c58c11a7b912d7c345ff2532abb17d1c512e5",
        "job_mark": {
          "run": "7b2d9f4e-1c3a-4d5b-8e6f-0a1b2c3d4e5f",
          "job": "c9e8d7f6-5a4b-4c3d-9e2f-1a0b9c8d7e6f"
        },
        "provenance": {
          "scheme": 1,
          "scan": "convert_init",
          "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
          "parameters": {"raw_path": "/raw/scan1", "plate_name": "plate"}
        },
        "nodes": [
          "3a00f74c1db793df0489d915ff93277ec5753b133f58e1d21075b211bdfa5e63",
          "c408c0ac47b3bab7e3772bebc29492eeb77a85bf79e8137f5bda7a5f243e1966"
        ]
      },
      "nodes": [
        "3a00f74c1db793df0489d915ff93277ec5753b133f58e1d21075b211bdfa5e63",
        "c408c0ac47b3bab7e3772bebc29492eeb77a85bf79e8137f5bda7a5f243e1966",
        "9d38e162a9f3e0a9296526b34fcc111ff78b6fab93af2a4993cf3f4c2d6e0bf2"
      ]
    }
  ],
  "missing": [{"path": "plate/A1/1_nuclei.zarr"}],
  "unlisted": ["plate/A1/2_nuclei.zarr"]
}
```

The example shows two of the [node records](glossary.md#node-record). The node record of the [unit](glossary.md#unit) comes from the
[ledger](glossary.md#ledger).

- `records` holds one node record for each [node](glossary.md#node), the [dataset](glossary.md#dataset) included.
- `jobs` holds the [job line](glossary.md#job-line) of each [applied job](glossary.md#applied-job). A [probe](glossary.md#probe) is not in this list.
- `scans` holds one entry for each [scan](glossary.md#scan). `probe` is the job line of the last probe.
  `nodes` is the [list](glossary.md#list-of-a-scan) of the scan, as hashes. A [hash](glossary.md#hash) of `nodes` that `probe` does not
  hold is a node that the last probe did not see: here the unit.
- `missing` and `unlisted` name the [missing nodes](glossary.md#missing-node) and the folders of [unlisted data](glossary.md#unlisted-data).

The [server](glossary.md#server) replaces what it stores about the dataset with the [sync result](glossary.md#sync-result), in one
write: the node records, the job lines of the applied jobs, and the [list](glossary.md#list-of-a-scan) and the last
probe of each scan. A node record of the server that the sync result does not have is a
[record](glossary.md#record) of a node that no longer exists.

The server changes nothing for a missing node and for unlisted data. A [user](glossary.md#user) can start
a [delete](glossary.md#delete) for them, see [delete](delete.md).

### A dataset on another server

The [ledger](glossary.md#ledger) is a file of the [dataset](glossary.md#dataset), so it moves with the dataset. A [server](glossary.md#server) that is new
for the dataset gets the [node records](glossary.md#node-record), the [applied jobs](glossary.md#applied-job) and the [scans](glossary.md#scan) from a [sync](glossary.md#sync). The
next [run](glossary.md#run) of the same [workflow](glossary.md#workflow) starts no [job](glossary.md#job), and the server accepts the [run request](glossary.md#run-request)
with no new [probe](glossary.md#probe).

The [records](glossary.md#record) of a run and of a probe are in the [database](glossary.md#database) of the first server. So the
[user](glossary.md#user) loses the history on the new server: the runs, the [error texts](glossary.md#error-text) of the jobs and the
[scan results](glossary.md#scan-result).

### A dataset that lost its ledger

A [user](glossary.md#user) loses each [auxiliary node](glossary.md#auxiliary-node) and each [node with no data](glossary.md#node-with-no-data) when the [ledger](glossary.md#ledger) is lost. No
[document](glossary.md#document) holds them. The [sync](glossary.md#sync) builds the rest from the documents:

- the [node record](glossary.md#node-record) of each [node](glossary.md#node) with a document,
- one [job line](glossary.md#job-line) for each [provenance](glossary.md#provenance) that a document holds, with the [hashes](glossary.md#hash) of the nodes
  that hold it,
- for each [scan](glossary.md#scan) that a provenance names, the nodes with a document that name it.

The sync writes these lines in a new ledger. A new [probe](glossary.md#probe) returns the [units](glossary.md#unit) of a scan
again, with the same hashes. A [job](glossary.md#job) that created only auxiliary nodes is no longer
applied, and the next [run](glossary.md#run) creates it again.

One case stays wrong. A job that created a node with a document and an auxiliary node
stays applied, and its auxiliary node does not come back. The user deletes a node of
the job, and the next run creates the job again.

### What the sync cannot see

The [sync](glossary.md#sync) reads [documents](glossary.md#document) and no array. When a [user](glossary.md#user) changes the [data of a node](glossary.md#data-of-a-node) in
another tool, the [node](glossary.md#node) retains its [hash](glossary.md#hash), and the sync finds no difference. The user
deletes the nodes that a [job](glossary.md#job) created from the changed node, see [delete](delete.md).

Fractal has no operation to rename or to move a node inside a [dataset](glossary.md#dataset). When a user
moves a node without Fractal, the sync names the old path as a [missing node](glossary.md#missing-node) and the new
folder as [unlisted data](glossary.md#unlisted-data).

## Examples

A test checks each example of the sync input and of the [sync result](glossary.md#sync-result) against its
model. The mock has no [sync](glossary.md#sync).

```
uv run pytest tests/test_documents.py
```
