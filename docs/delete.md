# Delete

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/delete/common.py) | every version | `DeleteResult`, `KeptNode`, `Kept` | [`delete-result`](../schemas/delete-result.schema.json) |

The delete removes nodes that the [apply](apply.md) listed, and reads the kept mark of
the [node](node.md) chapter on disk.

## Purpose

At the end of a run, no node has a provenance that the workflow does not require
(principle 3). A task only creates nodes, and does not delete a node (principle 7).
Because of these two principles, the framework must remove a node that the workflow no
longer requires.

This chapter defines the system task delete and the delete result. The delete removes
each node of a list from the node that holds it, and removes its folder. The delete
result is what one delete returns to the server.

The implementer of the delete implements this chapter.

This chapter does not define which nodes a run deletes. The engine returns the nodes to
delete, see [run](run.md). A user can also start a delete, see "A delete that a user
starts".

## Mechanism

### One delete at a time

A task and the harness remove nothing. Only the delete and the [bury](bury.md) remove a
node. So the server knows every node that no longer exists, from a delete result or a
bury result.

The delete receives three inputs: the dataset record, the node records of the dataset,
and the node references of the nodes to delete. The delete runs when no job and no
apply runs on the dataset. So only one writer changes the lists.

The delete opens files, so the delete runs where the dataset is. The server opens no
file of the dataset, and receives the delete result.

### A delete that a user starts

A user can start a delete outside a run. The user names nodes, and the engine returns
the nodes to delete. The nodes to delete are these nodes, each node that a job created
from them, and each node inside them. The engine follows the records as a run does, see
[run](run.md).

The user can also name a missing node or a folder of unlisted data, from a sync
result. See [sync](sync.md). No record names them, so the engine adds nothing for them.

The server refuses this delete in two cases: a run record of the dataset is `active`, or
a node to delete is a kept node. The server writes the stored delete before the delete
starts, as the loop does. This stored delete has no id of a run.

```json
{
  "dataset": "screen",
  "nodes": [{"path": "plate.zarr/A/1/1/labels/nuclei"}]
}
```

The next run creates the job of each removed node again, because the node is absent. So
this delete is the way to create a result again. For example, a user corrects the label
of image `0` without Fractal, and deletes the table that `measure` created from the
label. The label stays, and the next run creates the table from the corrected label.

### The kept nodes

A run does not delete a kept node. The engine reads the kept marks in the node records,
and decides what stays for each kept node, see [run](run.md). So the nodes to delete
have no kept node that the server knows.

A user can also write a kept mark directly in the document of a node, without Fractal.
Then the node record does not have the kept mark until a [sync](sync.md). Without a
sync, only the delete can find the kept mark.

Before the delete removes a node, the delete reads the document of each node to delete
and of each node inside it. The node records name the nodes inside, so the delete
searches no folder.

When the delete finds a kept mark, the delete removes no node. The engine named the
nodes to delete without the kept mark, so nodes that must stay can be among them. The
delete result names each kept node that the delete found. The server writes each kept
mark in its node record, and the engine names the nodes again.

### One node

For each node that the delete removes, the delete does two steps.

1. **List.** The delete removes the node from the list of the node that holds it. The
   delete writes on that node only.
2. **Folder.** The delete removes the folder of the node, with the nodes inside it.

The list comes first. So when a delete stops in the middle, no list names a node that
no longer exists. The data that stays is data that no document names.

The delete does nothing for a node that no longer exists. So the delete can run again
with the same nodes to delete. The disk does not change, and the delete result is the
same.

In three cases, the delete does one action only.

- **A missing node.** The delete removes the node from its list.
- **Unlisted data.** The delete removes the folder.
- **A buried node.** The delete removes the node record from the graveyard, see
  [bury](bury.md).

### The delete result

The delete result has two lists: the nodes to delete that no longer exist after the
delete, and the kept nodes that the delete found. The delete result has no absolute
folder.

A delete can start again after it stopped, see [records of a run](run-records.md). Then
the delete can find a new kept mark, and remove no other node. The first list still
names the nodes that the delete removed before it stopped.

```json
{
  "removed": [],
  "kept": [
    {
      "node": {"path": "plate.zarr/A/1/0/labels/nuclei"},
      "kept": {"reason": "corrected by hand"}
    }
  ]
}
```

The server removes the node record of each node of the first list.

### OME-Zarr 0.5

0.5 lists each role in its own way, so the delete has one rule for each role. The list
of rules is closed. Each rule removes the node from the list where the
[apply](apply.md) wrote it, and then removes the folder of the node.

| role | the delete removes the node from |
| --- | --- |
| `plate` | `nodes` in `fractal_dataset.json` |
| `well` | `wells` in the metadata of the plate |
| `image` | `images` in the metadata of the well, or `nodes` in `fractal_dataset.json` |
| `label` | the group `<image>/labels` |
| `table` | the group `<node>/tables` |

The delete leaves `rows` and `columns` of a plate as they are. A plate with no well is
not valid 0.5. A run leaves such a plate only when the workflow requires the plate and
none of its wells.

### OME-Zarr 1.x

1.x lists every node in the same way, so the delete has one rule for every node. The
delete removes the entry that names the node from the `nodes` of the collection that
holds it. Then the delete removes the folder of the node.

## Witness

[`mock/witnesses/delete_05.py`](../mock/witnesses/delete_05.py) and
[`mock/witnesses/delete_1x.py`](../mock/witnesses/delete_1x.py), one script for each
OME-Zarr version.

```
uv run python -m mock.witnesses.delete_05
uv run python -m mock.witnesses.delete_1x
```
