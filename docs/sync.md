# Sync

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/sync/common.py) | every version | `SyncInput` | [`sync-input`](../schemas/sync-input.schema.json) |
| | | `SyncResult`, `ScanList` | [`sync-result`](../schemas/sync-result.schema.json) |

The sync returns the node records of the [node](node.md) chapter and the job lines of
the [ledger](ledger.md) chapter.

## Purpose

The disk is authoritative for the nodes (principle 5). The server can build its records
of a dataset again from the disk. A user can change the disk without Fractal, or move
the dataset to another server.

This chapter defines the system task sync, the sync input and the sync result. The sync
reads the dataset on disk and returns what the server stores about the dataset.

The implementer of the sync implements this chapter.

## Mechanism

### The sync input

The sync receives one document, the sync input. It holds the dataset record.

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"}
}
```

The server refuses a sync while a run record of the dataset is `active`, or while a
probe or another system task runs on the dataset. So no job writes while the sync
reads.

### What the sync reads

The sync starts at the document of the dataset and follows the lists, from each node to
the nodes that it lists. The sync reads the document of each listed node.

- **A node with a provenance.** The sync returns its node record, from the document.
  For such a node, the document is right and the ledger is not read.
- **A listed node with no provenance.** No job created the node, and the framework does
  not know it. The sync returns no node record for the node and does not read inside
  the node. A native list of 0.5 can name such a node.
- **A listed node with no document.** A user removed the folder without Fractal. The
  sync names the node as `missing`.

The sync also searches for a document that no list names. Such data is unlisted: a job
that failed left it, or a delete that stopped, or another tool wrote it. The sync names
each folder of unlisted data.

Then the sync reads the [ledger](ledger.md). Two kinds of node have no document:

- **An auxiliary node.** The sync returns its node record from its node line and its
  job line.
- **A node with no data.** The sync returns its node record in the same way, with the
  state `no_data`. See [clear](clear.md).

The sync returns such a node record only when it returns the node record of the parent.
For example, a user removes the folder of a well without Fractal. The sync names the
well as missing, and returns no node record for the units of the well.

### The applied jobs and the scans

The sync returns two more lists from the ledger.

- **The applied jobs.** The sync returns the last job line of each job whose nodes all
  have a node record in the sync result. It also returns the job line of a job with no
  node, when each node that its provenance names has a node record.
- **The scans.** For each scan that a job line names, the sync returns the job line of
  the last probe and the hashes of the list of the scan. See [scan](scan.md).

With these lists, the engine creates no job that is applied, and the server knows if a
scan has probed.

### What the sync writes

The sync writes two files.

- **The document of the dataset.** When the folder has no document of the dataset, the
  sync writes the document, with the name and the OME-Zarr version of the dataset
  record. So a new dataset exists before any job.
- **The ledger.** For each node with a document and no ledger entry, the sync writes
  the node line and, when the ledger does not hold it, the job line. The document holds
  the hash, the provenance and the job mark of the node.

The sync writes the ledger before it returns. So the sync result and the ledger agree.
The sync changes no other file. The sync lists nothing and removes nothing.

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

The example shows two of the node records. The node record of the unit comes from the
ledger.

- `records` holds one node record for each node, the dataset included.
- `jobs` holds the job line of each applied job. A probe is not in this list.
- `scans` holds one entry for each scan. `probe` is the job line of the last probe.
  `nodes` is the list of the scan, as hashes. A hash of `nodes` that `probe` does not
  hold is a node that the last probe did not see: here the unit.
- `missing` and `unlisted` name the missing nodes and the folders of unlisted data.

The server replaces what it stores about the dataset with the sync result, in one
write: the node records, the job lines of the applied jobs, and the list and the last
probe of each scan. A node record of the server that the sync result does not have is a
record of a node that no longer exists.

The server changes nothing for a missing node and for unlisted data. A user can start
a delete for them, see [delete](delete.md).

### A dataset on another server

The ledger is a file of the dataset, so it moves with the dataset. A server that is new
for the dataset gets the node records, the applied jobs and the scans from a sync. The
next run of the same workflow starts no job, and the server accepts the run request
with no new probe.

The records of a run and of a probe are in the database of the first server. So the
user loses the history on the new server: the runs, the error texts of the jobs and the
scan results.

### A dataset that lost its ledger

A user loses each auxiliary node and each node with no data when the ledger is lost. No
document holds them. The sync builds the rest from the documents:

- the node record of each node with a document,
- one job line for each provenance that a document holds, with the hashes of the nodes
  that hold it,
- for each scan that a provenance names, the nodes with a document that name it.

The sync writes these lines in a new ledger. A new probe returns the units of a scan
again, with the same hashes. A job that created only auxiliary nodes is no longer
applied, and the next run creates it again.

One case stays wrong. A job that created a node with a document and an auxiliary node
stays applied, and its auxiliary node does not come back. The user deletes a node of
the job, and the next run creates the job again.

### What the sync cannot see

The sync reads documents and no array. When a user changes the data of a node in
another tool, the node retains its hash, and the sync finds no difference. The user
deletes the nodes that a job created from the changed node, see [delete](delete.md).

Fractal has no operation to rename or to move a node inside a dataset. When a user
moves a node without Fractal, the sync names the old path as a missing node and the new
folder as unlisted data.

## Witness

The examples of the sync input and of the sync result are the witness. A test checks
each one against its model. The mock has no sync.

```
uv run pytest tests/test_documents.py
```
