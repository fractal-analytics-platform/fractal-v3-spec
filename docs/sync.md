# Sync

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/sync/common.py) | every version | `SyncResult` | [`sync-result`](../schemas/sync-result.schema.json) |

The sync returns the node records of the [node](node.md) chapter.

## Purpose

The disk is authoritative for the nodes (principle 5). The node records can be built
again from the disk. A user can change the disk without Fractal: the user writes a
kept mark directly on disk, or moves the dataset to another server.

This chapter defines the system task sync and the sync result. The sync reads the
dataset on disk and returns the node records again.

The implementer of the sync implements this chapter.

## Mechanism

### What the sync reads

The sync receives the dataset record. The sync starts at the document of the dataset
and follows the lists, from each node to the nodes that it lists. The sync reads the
document of each listed node.

- **A node with a provenance.** The sync returns its node record: the node reference,
  the type, the name, the parent, the Fractal trait, the provenance, the job mark and
  the kept mark.
- **A listed node with no provenance.** No job created the node, and the framework does
  not know it. The sync returns no node record for the node and does not read inside
  the node. A native list of 0.5 can name such a node.
- **A listed node with no document.** A user removed the folder without Fractal. The
  sync names the node as `missing`.

The sync also reads the graveyard, and returns the node record of each buried node, see
[bury](bury.md).

The sync also searches for a document that no list names. Such data is unlisted: a job
that failed left it, or a delete that stopped, or another tool wrote it. The sync names
each folder of unlisted data.

The server refuses a sync while a run record of the dataset is `active`. So no job
writes while the sync reads.

### What the sync writes

The sync writes one document. When the folder has no document of the dataset, the sync
writes the document, with the name and the OME-Zarr version of the dataset record. So a
new dataset exists before any job.

The sync changes no other file. The sync lists nothing and removes nothing.

### The sync result

The sync result has the node records, the missing nodes and the folders of unlisted
data.

```json
{
  "records": [
    {
      "path": ".",
      "type": "collection",
      "name": "screen",
      "hash": "76136dee758e894146c620e9cc38a53313bc470daacca979fd856e2f905bc3e1"
    }
  ],
  "missing": [{"path": "plate.zarr/A/1/1/labels/nuclei"}],
  "unlisted": ["plate.zarr/A/1/2/labels/nuclei"]
}
```

The server replaces the node records of the dataset with the node records of the sync
result, in one write. A node record of the server that the sync result does not have is
a record of a node that no longer exists.

The server changes nothing for a missing node and for unlisted data. A user can start
a delete for them, see [delete](delete.md). The delete removes a missing node from its
list, and removes the folder of unlisted data.

### What the sync cannot see

The sync reads documents and no array. When a user changes the data of a node in
another tool, the node retains its provenance, and the sync finds no difference. The
user deletes the nodes that a job created from the changed node, see
[delete](delete.md).

A user who moves a node without Fractal loses each node that a job created from it. A
provenance names its inputs by their paths, so each of these nodes names the old path.
After a sync, the next run deletes these nodes and creates them again. Fractal has no
operation to rename or to move a node inside a dataset.

### OME-Zarr 0.5

0.5 fixes the folder of a node below the root, see [apply](apply.md). So the sync
searches for unlisted data in these folders only: the wells of a plate, the images of a
well, and the groups `labels` and `tables`. At the root, the sync searches the folders
of the dataset for a Zarr group that `fractal_dataset.json` does not name.

### OME-Zarr 1.x

In 1.x the folder of a node is free. The sync searches every folder of the dataset. The
sync does not search inside a node that is not a collection.

## Witness

The example of the sync result is the witness. A test checks it against the
`SyncResult` model. The mock has no sync.

```
uv run pytest tests/test_documents.py
```
