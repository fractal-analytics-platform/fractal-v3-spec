# Delete

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/delete/common.py) | every version | `DeleteInput` | [`delete-input`](../schemas/delete-input.schema.json) |
| | | `DeleteResult` | [`delete-result`](../schemas/delete-result.schema.json) |

The [delete](glossary.md#delete) removes [nodes](glossary.md#node) that the [apply](apply.md) listed, and writes the state `gone`
in the [ledger](ledger.md).

## Purpose

At the end of a [run](glossary.md#run), the [dataset](glossary.md#dataset) holds no [node](glossary.md#node) that the [workflow](glossary.md#workflow) does not require
(principle 3). A [task](glossary.md#task) only creates nodes, and does not delete a node (principle 7).
Because of these two principles, the [framework](glossary.md#framework) must remove a node that the workflow no
longer requires.

This [chapter](glossary.md#chapter) defines the [system task](glossary.md#system-task) delete, the delete input and the [delete result](glossary.md#delete-result).

The implementer of the [delete](glossary.md#delete) implements this chapter.

This chapter does not define which nodes a run deletes. The [engine](glossary.md#engine) returns the nodes to
delete, see [run](run.md). A [user](glossary.md#user) can also start a delete, see "A delete that a user
starts".

## Mechanism

### The delete input

A [task](glossary.md#task) and the [harness](glossary.md#harness) remove nothing. Only the [delete](glossary.md#delete) removes a [node](glossary.md#node), and only the
[clear](clear.md) removes the [data of a node](glossary.md#data-of-a-node). So the [server](glossary.md#server) knows every node that no
longer exists from a [delete result](glossary.md#delete-result).

The delete receives one [document](glossary.md#document), the delete input: the [dataset record](glossary.md#dataset-record) and the [node
references](glossary.md#node-reference) of the nodes to delete.

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"},
  "nodes": [
    {"path": "plate/A1/9_nuclei.zarr"},
    {"path": "plate/B3"}
  ]
}
```

The delete starts only when no [job](glossary.md#job) and no [apply](glossary.md#apply) runs on the [dataset](glossary.md#dataset). So only one writer
changes the [lists](glossary.md#list) and the [ledger](glossary.md#ledger). In a [run](glossary.md#run), the [loop](glossary.md#loop) also waits until no [job
result](glossary.md#job-result) waits for its apply, see [run](run.md).

### One node

For each [node](glossary.md#node) of the delete input, the [delete](glossary.md#delete) does three steps.

1. **Ledger.** The delete writes a [state line](glossary.md#state-line) with `gone` for the node, and for each
   [ledger entry](glossary.md#ledger-entry) inside the node.
2. **List.** The delete removes the node from the [list](glossary.md#list) of the node that holds it. The
   delete writes on that node only.
3. **Folder.** The delete removes the folder of the node, with the nodes inside it.

A ledger entry is inside a node when its path is the folder of the node or a folder
below it. So the delete of a well also ends the ledger entry of each [unit](glossary.md#unit) of the well
and of each image in the well.

The [ledger](glossary.md#ledger) comes first, and then the list. So when a delete stops in the middle, the
ledger names no node that the delete removed, and no list names a folder that no longer
exists.

The delete does nothing for a node that no longer exists. So the delete can run again
with the same delete input. The [dataset](glossary.md#dataset) does not change, and the [delete result](glossary.md#delete-result) is the
same.

In four cases, the delete does not do the three steps.

- **An auxiliary node.** The delete writes `gone`. The node has no list [entry](glossary.md#entry) and no
  folder.
- **A node with no data.** The delete writes `gone`. The [clear](glossary.md#clear) removed the list entry
  and the folder, see [clear](clear.md).
- **A missing node.** The delete writes `gone` for the ledger entries, and removes the
  node from its list.
- **Unlisted data.** The delete removes the folder.

### A foreign node

A [user](glossary.md#user) keeps the data of a [foreign node](glossary.md#foreign-node) that the delete input names. The [task](glossary.md#task) did not
write that data, so the [framework](glossary.md#framework) cannot create it again. The [delete](glossary.md#delete) writes `gone` and
removes the [node](glossary.md#node) from its [list](glossary.md#list). Then the delete removes what the [harness](glossary.md#harness) wrote in the
[document](glossary.md#document) of the node: the [Fractal block](glossary.md#fractal-block) in 0.5, and the three [traits](glossary.md#trait) of Fractal in [1.x](glossary.md#1x).
The folder stays.

After this delete, the folder is [unlisted data](glossary.md#unlisted-data), and the [sync](sync.md) names it. A
later [job](glossary.md#job) of the foreign [output](glossary.md#output) finds the data, and the [apply](glossary.md#apply) lists the node again.

A user loses the data of a foreign node that is inside a deleted node. For example, a
label that a person made is in the folder of its image in 0.5. The delete of the image
removes the folder of the image, with the label. The [preview](glossary.md#preview) names each such foreign
node before a [run](glossary.md#run), see [run](run.md).

### The delete result

The [delete result](glossary.md#delete-result) has two lists.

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

- `removed` names each [node](glossary.md#node) that has the state `gone` after the [delete](glossary.md#delete): the nodes of
  the delete input, and each node inside them.
- `job_hashes` holds the [hash](glossary.md#hash) of each [job](glossary.md#job) that is no longer applied.

A job is applied only while each of its nodes exists. So a job is no longer applied
when the delete removes one of its nodes. A job that created no node is no longer
applied when the delete removes a node that its [provenance](glossary.md#provenance) names. A [probe](glossary.md#probe) is never in
`job_hashes`: the [list](glossary.md#list-of-a-scan) of its [scan](glossary.md#scan) loses the removed nodes, and the probe stays.

The [server](glossary.md#server) removes the [node record](glossary.md#node-record) of each node of `removed`, and the [job line](glossary.md#job-line) of each
job of `job_hashes`, in one write. The [engine](glossary.md#engine) then creates each of these jobs again when the
[workflow](glossary.md#workflow) requires it. The delete result has no absolute folder.

### A delete that a user starts

A [user](glossary.md#user) can start a [delete](glossary.md#delete) outside a [run](glossary.md#run). The user names [nodes](glossary.md#node), and the [engine](glossary.md#engine) returns
the nodes to delete. The nodes to delete are these nodes, each node that a [job](glossary.md#job) created
from them, each node inside them, and each other node of their jobs. The engine follows
the [records](glossary.md#record) as a run does, see [run](run.md).

The user can also name a [missing node](glossary.md#missing-node) or a folder of [unlisted data](glossary.md#unlisted-data), from a [sync
result](glossary.md#sync-result). See [sync](sync.md). No record names them, so the engine adds nothing for them.

The [server](glossary.md#server) refuses this delete while a [run record](glossary.md#run-record) of the [dataset](glossary.md#dataset) is `active`, or while
a [probe](glossary.md#probe) or another [system task](glossary.md#system-task) runs on the dataset. A run that stopped can leave a
waiting job result. Before this delete, the server starts the apply on each waiting job
result of the dataset. The engine returns the nodes
to delete after that apply, see [server](server.md). The server writes the [stored delete](glossary.md#stored-delete)
before the delete starts, as the [loop](glossary.md#loop) does. This stored delete has no id of a run.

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

0.5 [lists](glossary.md#list) each [role](glossary.md#role) in its own way, so the [delete](glossary.md#delete) has one rule for each role. The list
of rules is closed. Each rule removes the [node](glossary.md#node) from the list where the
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

A plate with no well and a well with no image are not valid 0.5. A [run](glossary.md#run) leaves such a
node only when the [workflow](glossary.md#workflow) requires the node and none of the nodes inside it.

### OME-Zarr 1.x

[1.x](glossary.md#1x) [lists](glossary.md#list) every [node](glossary.md#node) in the same way, so the [delete](glossary.md#delete) has one rule for every node. The
delete removes the [entry](glossary.md#entry) that names the node from the `nodes` of the [collection](glossary.md#collection) that
holds it.

## Examples

A test checks each example of the delete input and of the [delete result](glossary.md#delete-result) against its
model.

```
uv run pytest tests/test_documents.py
```

[`mock/examples/delete_05.py`](../mock/examples/delete_05.py) and
[`mock/examples/delete_1x.py`](../mock/examples/delete_1x.py) delete one label in each
OME-Zarr version, two times: the [ledger](glossary.md#ledger), the [list](glossary.md#list), the folder, and the [job](glossary.md#job) that is no
longer applied. The [delete](glossary.md#delete) of the mock has one 0.5 rule, for a label.

```
uv run python -m mock.examples.delete_05
uv run python -m mock.examples.delete_1x
```
