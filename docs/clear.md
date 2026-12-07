# Clear

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/clear/common.py) | every version | `ClearInput` | [`clear-input`](../schemas/clear-input.schema.json) |
| | | `ClearResult` | [`clear-result`](../schemas/clear-result.schema.json) |

The field `temporary` of a [step](glossary.md#step) is a shape of the [workflow](workflow.md) [chapter](glossary.md#chapter). The
state `no_data` is a state of the [ledger](ledger.md) chapter and of the [node record](glossary.md#node-record).
The field `clears` of a [plan](glossary.md#plan) is a shape of the [run](run.md) chapter.

## Purpose

A [user](glossary.md#user) marks a [step](glossary.md#step) as temporary: its [nodes](glossary.md#node) are only for later steps, and the user
wants the disk space back (W8). A [delete](glossary.md#delete) cannot serve this. A [run](glossary.md#run) creates the [job](glossary.md#job) of a
deleted node again, and deletes what a job created from a deleted node.

This [chapter](glossary.md#chapter) defines the [temporary step](glossary.md#temporary-step), the [node with no data](glossary.md#node-with-no-data), the [system task](glossary.md#system-task) [clear](glossary.md#clear),
the clear input and the [clear result](glossary.md#clear-result).

The implementer of the clear implements the section "The clear". The implementer of
the [engine](glossary.md#engine) implements the other sections.

## Mechanism

### The temporary step

A [step](glossary.md#step) can say `temporary: true`. Then the [framework](glossary.md#framework) removes the data of the [nodes](glossary.md#node) of
the step when no later [job](glossary.md#job) needs the data. The [node records](glossary.md#node-record) stay.

With this mark, the [user](glossary.md#user) states one fact: the [task](glossary.md#task) of the step creates the same data
when it runs again with the same [hash](glossary.md#hash). The framework does not check this fact. A node
that a job created from a temporary node stays, also after a job creates the data of
the temporary node again.

For example, the step `measure` is temporary, and `well_table` takes its tables. After
`well_table` is [closed](glossary.md#closed-step), the [clear](glossary.md#clear) removes the data of the 384 tables of `measure`.

### The node with no data

A [node with no data](glossary.md#node-with-no-data) has a [node record](glossary.md#node-record) and a [ledger entry](glossary.md#ledger-entry), both with the state
`no_data`. No [list](glossary.md#list) names the [node](glossary.md#node) and its folder does not exist. So the [dataset](glossary.md#dataset) stays
valid OME-Zarr, and a reader finds no node without data.

A node exists and is [current](glossary.md#current-node) by its [record](glossary.md#record). So the rules of every node hold for a node
with no data:

- The [job](glossary.md#job) that created the node stays an [applied job](glossary.md#applied-job), and the [engine](glossary.md#engine) does not create
  it again.
- A [selection](glossary.md#selection) selects the node as it selects any node.
- A node that a job created from the node stays current.

### Which nodes a plan clears

The [plan](glossary.md#plan) names the [nodes](glossary.md#node) to clear in `clears`. A plan names a node of a [temporary step](glossary.md#temporary-step)
only when each [step](glossary.md#step) that can take the node is [closed](glossary.md#closed-step). A step can take the node when a
[selection](glossary.md#selection) of the step names the temporary step, directly or through a [source](glossary.md#source). Before
that, a [job](glossary.md#job) that is not yet in a plan can still need the data.

A [failed job](glossary.md#failed-job) leaves its step open. So after a failed job the data of the temporary
nodes stays, and the next [run](glossary.md#run) finds its inputs.

When the plan names a node, it also names two kinds of node, until it finds no more:

- each node inside a node to clear, because the clear removes the folder of a node with
  the nodes inside,
- each other node of the job of a node to clear, because the job writes every one of
  its nodes when it runs again.

The condition holds for each of these nodes: each step that can take one of them is
closed.

A [user](glossary.md#user) loses the [data of a node](glossary.md#data-of-a-node) of another step that is inside a temporary node. In
0.5, a label and a table are inside their image. So a temporary step that creates
images also clears what later steps put inside these images.

```json
{
  "deletes": [],
  "clears": [{"path": "plate.zarr/A/1/0/tables/nuclei"}],
  "jobs": [],
  "blocked": [],
  "refused": [],
  "steps": [
    {"step": "measure", "jobs": 0, "exist": 384, "waiting": 0, "blocked": 0,
     "refused": 0, "closed": true},
    {"step": "well_table", "jobs": 0, "exist": 96, "waiting": 0, "blocked": 0,
     "refused": 0, "closed": true}
  ]
}
```

### The clear

The [clear](glossary.md#clear) is a [system task](glossary.md#system-task). The clear receives one [document](glossary.md#document), the clear input: the
[dataset record](glossary.md#dataset-record) and the [node references](glossary.md#node-reference) of the [nodes](glossary.md#node) to clear.

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "0.5"},
  "nodes": [{"path": "plate.zarr/A/1/0/tables/nuclei"}]
}
```

The [loop](glossary.md#loop) starts the clear after each [delete](glossary.md#delete) and before the [jobs](glossary.md#job), see [run](run.md). As
the delete, the clear starts only when no job and no [apply](glossary.md#apply) runs on the [dataset](glossary.md#dataset) and
no [job result](glossary.md#job-result) waits. The clear removes the folder of a node with the nodes inside,
and a waiting job result can have new data in that folder. The loop
writes the nodes in the [database](glossary.md#database) before the clear starts, as a [stored delete](glossary.md#stored-delete) with
`system_task: "clear"`. A later run finishes a clear that stopped, as it finishes a delete. See
[records of a run](run-records.md).

For each node, the clear does three steps.

1. **Ledger.** The clear writes a [state line](glossary.md#state-line) with `no_data` for the node, and for each
   [ledger entry](glossary.md#ledger-entry) inside the node that has the state `data`. An [auxiliary node](glossary.md#auxiliary-node) has no
   data, and its ledger entry stays `data`.
2. **List.** The clear removes the node from the [list](glossary.md#list) of the node that holds it, with
   the rule of the [delete](delete.md) for the OME-Zarr version.
3. **Folder.** The clear removes the folder of the node.

```json
{
  "line": "state",
  "hash": "1e13cc16d6331a36d92eb638e6c30da5797491dd2fc324148660f9c73a9e5195",
  "state": "no_data"
}
```

The [ledger](glossary.md#ledger) comes first. After the folder is removed, only the ledger holds the node.
The clear does nothing for a node that has no data already, so it can run again with
the same clear input. The [clear result](glossary.md#clear-result) is the same.

The [clear result](glossary.md#clear-result) names each node that has no data after the clear: the nodes of the
clear input, and each node inside them that has the state `no_data`.

```json
{
  "cleared": [{"path": "plate.zarr/A/1/0/tables/nuclei"}]
}
```

The [server](glossary.md#server) writes the state `no_data` in the [node record](glossary.md#node-record) of each of these nodes, in one
write.

### A job that takes a node with no data

A [job](glossary.md#job) needs the data of each [node](glossary.md#node) that it takes. A [plan](glossary.md#plan) holds no job that takes a node
with the state `no_data`.

A job that is not applied can take such a node, for example after the [user](glossary.md#user) changes a [parameter](glossary.md#parameter)
of `well_table`. Then the plan holds the job that created the node, and the first job
is a [waiting candidate](glossary.md#waiting-candidate). The job that creates the data again is a job like any other, in
`jobs` of the plan, and it has the [hash](glossary.md#hash) of the [applied job](glossary.md#applied-job). When the node has its
data again, the first job is [ready](glossary.md#ready-job).

| plan | what the plan holds |
| --- | --- |
| 1 | the jobs of `measure` for the tables of the well, with the same hashes |
| 2 | the job of `well_table` for the well |
| 3 | the tables of the well in `clears` |

When a node that the job of plan 1 takes has no data, the job of that node comes
first, in the same way.

The [apply](apply.md) of the job [lists](glossary.md#list) the node again and writes a [state line](glossary.md#state-line) with
`data`. The [node record](glossary.md#node-record) gets the state `data`. The hash of the node does not change, so
no other [record](glossary.md#record) changes.

The hash holds the version of the [task](glossary.md#task). A [node with no data](glossary.md#node-with-no-data) is [current](glossary.md#current-node) only while its
[step](glossary.md#step) names that version. So the job that creates the data again has the task version
that the [workflow](glossary.md#workflow) names.

- A job that fails to create the data again is a [failed job](glossary.md#failed-job). The node keeps the state
  `no_data`, and the job that takes the node waits.
- The job creates every node of the job again, also the nodes that no job of the plan
  takes.

### A node with no data that is not current

A [user](glossary.md#user) who changes a [parameter](glossary.md#parameter) of a [temporary step](glossary.md#temporary-step) loses its [nodes](glossary.md#node) and each node that a
[job](glossary.md#job) created from them. The nodes are no longer [current](glossary.md#current-node), and the [run](glossary.md#run) deletes them. For a
[node with no data](glossary.md#node-with-no-data), the [delete](glossary.md#delete) writes the state `gone` and nothing else.

A user can also start a delete for a node with no data.

## Examples

A test checks each example of this page against its model. The mock has no [clear](glossary.md#clear).

```
uv run pytest tests/test_documents.py
```
