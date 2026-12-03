# Delete

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/delete/common.py) | every version | `DeleteInput` | [`delete-input`](../schemas/delete-input.schema.json) |
| | | `DeleteResult` | [`delete-result`](../schemas/delete-result.schema.json) |

The delete removes nodes that the [apply](apply.md) listed, and writes the state `gone`
in the [ledger](ledger.md).

## Purpose

At the end of a run, the dataset holds no node that the workflow does not require
(principle 3). A task only creates nodes, and does not delete a node (principle 7).
Because of these two principles, the framework must remove a node that the workflow no
longer requires.

This chapter defines the system task delete, the delete input and the delete result.

The implementer of the delete implements this chapter.

This chapter does not define which nodes a run deletes. The engine returns the nodes to
delete, see [run](run.md). A user can also start a delete, see "A delete that a user
starts".

## Mechanism

### The delete input

A task and the harness remove nothing. Only the delete removes a node, and only the
[clear](clear.md) removes the data of a node. So the server knows every node that no
longer exists from a delete result.

The delete receives one document, the delete input: the dataset record and the node
references of the nodes to delete.

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"},
  "nodes": [
    {"path": "plate/A1/9_nuclei.zarr"},
    {"path": "plate/B3"}
  ]
}
```

The delete starts only when no job and no apply runs on the dataset. So only one writer
changes the lists and the ledger.

### One node

For each node of the delete input, the delete does three steps.

1. **Ledger.** The delete writes a state line with `gone` for the node, and for each
   ledger entry inside the node.
2. **List.** The delete removes the node from the list of the node that holds it. The
   delete writes on that node only.
3. **Folder.** The delete removes the folder of the node, with the nodes inside it.

A ledger entry is inside a node when its path is the folder of the node or a folder
below it. So the delete of a well also ends the ledger entry of each unit of the well
and of each image in the well.

The ledger comes first, and then the list. So when a delete stops in the middle, the
ledger names no node that the delete removed, and no list names a folder that no longer
exists.

The delete does nothing for a node that no longer exists. So the delete can run again
with the same delete input. The dataset does not change, and the delete result is the
same.

In four cases, the delete does not do the three steps.

- **An auxiliary node.** The delete writes `gone`. The node has no list entry and no
  folder.
- **A node with no data.** The delete writes `gone`. The clear removed the list entry
  and the folder, see [clear](clear.md).
- **A missing node.** The delete writes `gone` for the ledger entries, and removes the
  node from its list.
- **Unlisted data.** The delete removes the folder.

### A foreign node

A user keeps the data of a foreign node that the delete input names. The task did not
write that data, so the framework cannot create it again. The delete writes `gone` and
removes the node from its list. Then the delete removes what the harness wrote in the
document of the node: the Fractal block in 0.5, and the three traits of Fractal in 1.x.
The folder stays.

After this delete, the folder is unlisted data, and the [sync](sync.md) names it. A
later job of the foreign output finds the data, and the apply lists the node again.

A user loses the data of a foreign node that is inside a deleted node. For example, a
label that a person made is in the folder of its image in 0.5. The delete of the image
removes the folder of the image, with the label. The preview names each such foreign
node before a run, see [run](run.md).

### The delete result

The delete result has two lists.

```json
{
  "removed": [
    {"path": "plate/A1/9_nuclei.zarr"},
    {"path": "plate/B3"},
    {"path": "plate/B3", "id": "unit/0"},
    {"path": "plate/B3/0.zarr"}
  ],
  "job_hashes": [
    "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
    "b7c2d9f0a1e34c5d8f6a7b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e"
  ]
}
```

- `removed` names each node that has the state `gone` after the delete: the nodes of
  the delete input, and each node inside them.
- `job_hashes` holds the hash of each job that is no longer applied.

A job is applied only while each of its nodes exists. So a job is no longer applied
when the delete removes one of its nodes. A job that created no node is no longer
applied when the delete removes a node that its provenance names. A probe is never in
`job_hashes`: the list of its scan loses the removed nodes, and the probe stays.

The server removes the node record of each node of `removed`, and the job line of each
job of `job_hashes`, in one write. The engine then creates each of these jobs again when the
workflow requires it. The delete result has no absolute folder.

### A delete that a user starts

A user can start a delete outside a run. The user names nodes, and the engine returns
the nodes to delete. The nodes to delete are these nodes, each node that a job created
from them, and each node inside them. The engine follows the records as a run does, see
[run](run.md).

The user can also name a missing node or a folder of unlisted data, from a sync
result. See [sync](sync.md). No record names them, so the engine adds nothing for them.

The server refuses this delete while a run record of the dataset is `active`, or while
a probe or another system task runs on the dataset. The server writes the stored delete
before the delete starts, as the loop does. This stored delete has no id of a run.

```json
{
  "dataset": "screen",
  "system_task": "delete",
  "nodes": [{"path": "plate.zarr/A/1/1/labels/nuclei"}]
}
```

The next run creates the job of each removed node again, because the job is no longer
applied. So this delete is the way to create a result again. For example, a user
corrects the label of image `0` without Fractal, and deletes the table that `measure`
created from the label. The label stays, and the next run creates the table from the
corrected label.

### OME-Zarr 0.5

0.5 lists each role in its own way, so the delete has one rule for each role. The list
of rules is closed. Each rule removes the node from the list where the
[apply](apply.md) wrote it.

| role | the delete removes the node from |
| --- | --- |
| `plate` | `nodes` in `fractal_dataset.json` |
| `well` | `wells` in the metadata of the plate |
| `image` | `images` in the metadata of the well, or `nodes` in `fractal_dataset.json` |
| `label` | the group `<image>/labels` |
| `table` | the group `<node>/tables` |

The delete leaves `rows`, `columns` and `acquisitions` of a plate as they are. So
`rowIndex` and `columnIndex` of each other well stay right.

A plate with no well and a well with no image are not valid 0.5. A run leaves such a
node only when the workflow requires the node and none of the nodes inside it.

### OME-Zarr 1.x

1.x lists every node in the same way, so the delete has one rule for every node. The
delete removes the entry that names the node from the `nodes` of the collection that
holds it.

## Examples

A test checks each example of the delete input and of the delete result against its
model.

```
uv run pytest tests/test_documents.py
```

[`mock/examples/delete_05.py`](../mock/examples/delete_05.py) and
[`mock/examples/delete_1x.py`](../mock/examples/delete_1x.py) delete one label in each
OME-Zarr version, two times: the ledger, the list, the folder, and the job that is no
longer applied. The delete of the mock has one 0.5 rule, for a label.

```
uv run python -m mock.examples.delete_05
uv run python -m mock.examples.delete_1x
```
