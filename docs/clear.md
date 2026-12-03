# Clear

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/clear/common.py) | every version | `ClearInput` | [`clear-input`](../schemas/clear-input.schema.json) |
| | | `ClearResult` | [`clear-result`](../schemas/clear-result.schema.json) |

The field `temporary` of a step is a shape of the [workflow](workflow.md) chapter. The
state `no_data` is a state of the [ledger](ledger.md) chapter and of the node record.
The field `clears` of a plan is a shape of the [run](run.md) chapter.

## Purpose

A user marks a step as temporary: its nodes are only for later steps, and the user
wants the disk space back (W8). A delete cannot serve this. A run creates the job of a
deleted node again, and deletes what a job created from a deleted node.

This chapter defines the temporary step, the node with no data, the system task clear,
the clear input and the clear result.

The implementer of the clear implements the section "The clear". The implementer of
the engine implements the other sections.

## Mechanism

### The temporary step

A step can say `temporary: true`. Then the framework removes the data of the nodes of
the step when no later job needs the data. The node records stay.

With this mark, the user states one fact: the task of the step creates the same data
when it runs again with the same hash. The framework does not check this fact. A node
that a job created from a temporary node stays, also after a job creates the data of
the temporary node again.

For example, the step `measure` is temporary, and `well_table` takes its tables. After
`well_table` is closed, the clear removes the data of the 384 tables of `measure`.

### The node with no data

A node with no data has a node record and a ledger entry, both with the state
`no_data`. No list names the node and its folder does not exist. So the dataset stays
valid OME-Zarr, and a reader finds no node without data.

A node exists and is current by its record. So the rules of every node hold for a node
with no data:

- The job that created the node stays an applied job, and the engine does not create
  it again.
- A selection selects the node as it selects any node.
- A node that a job created from the node stays current.

### Which nodes a plan clears

The plan names the nodes to clear in `clears`. A plan names a node of a temporary step
only when each step that can take the node is closed. A step can take the node when a
selection of the step names the temporary step, directly or through a source. Before
that, a job that is not yet in a plan can still need the data.

A failed job leaves its step open. So after a failed job the data of the temporary
nodes stays, and the next run finds its inputs.

When the plan names a node, it also names two kinds of node, until it finds no more:

- each node inside a node to clear, because the clear removes the folder of a node with
  the nodes inside,
- each other node of the job of a node to clear, because the job writes every one of
  its nodes when it runs again.

The condition holds for each of these nodes: each step that can take one of them is
closed.

A user loses the data of a node of another step that is inside a temporary node. In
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

The clear is a system task. The clear receives one document, the clear input: the
dataset record and the node references of the nodes to clear.

```json
{
  "dataset": {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "0.5"},
  "nodes": [{"path": "plate.zarr/A/1/0/tables/nuclei"}]
}
```

The loop starts the clear after the delete of the plan and before the jobs. The clear
starts only when no job and no apply runs on the dataset, as the delete. The loop
writes the nodes in the database before the clear starts, as a stored delete with
`clear: true`. A later run finishes a clear that stopped, as it finishes a delete. See
[records of a run](run-records.md).

For each node, the clear does three steps.

1. **Ledger.** The clear writes a state line with `no_data` for the node, and for each
   ledger entry inside the node that has the state `data`. An auxiliary node has no
   data, and its ledger entry stays `data`.
2. **List.** The clear removes the node from the list of the node that holds it, with
   the rule of the [delete](delete.md) for the OME-Zarr version.
3. **Folder.** The clear removes the folder of the node.

```json
{
  "line": "state",
  "hash": "1e13cc16d6331a36d92eb638e6c30da5797491dd2fc324148660f9c73a9e5195",
  "state": "no_data"
}
```

The ledger comes first. After the folder is removed, only the ledger holds the node.
The clear does nothing for a node that has no data already, so it can run again with
the same clear input.

The clear result names each node that has no data after the clear: the nodes of the
clear input, and each node inside them that had data.

```json
{
  "cleared": [{"path": "plate.zarr/A/1/0/tables/nuclei"}]
}
```

The server writes the state `no_data` in the node record of each of these nodes, in one
write.

### A job that takes a node with no data

A job needs the data of each node that it takes. A plan holds no job that takes a node
with the state `no_data`.

A job can be ready and take such a node, for example after the user changes a parameter
of `well_table`. Then the plan holds the job that created the node, and the first job
is a waiting candidate. The job that creates the data again is a job like any other, in
`jobs` of the plan, and it has the hash of the applied job.

| round | the plan holds |
| --- | --- |
| 1 | the jobs of `measure` for the tables of the well, with the same hashes |
| 2 | the job of `well_table` for the well |
| 3 | the tables of the well in `clears` |

When a node that the job of round 1 takes has no data, the job of that node comes
first, in the same way.

The [apply](apply.md) of the job lists the node again and writes a state line with
`data`. The node record gets the state `data`. The hash of the node does not change, so
no other record changes.

The hash holds the version of the task. A node with no data is current only while its
step names that version. So the job that creates the data again has the task version
that the workflow names.

- A job that fails to create the data again is a failed job. The node keeps the state
  `no_data`, and the job that takes the node waits.
- The job creates every node of the job again, also the nodes that no job of the plan
  takes.

### A node with no data that is not current

A user who changes a parameter of a temporary step loses its nodes and each node that a
job created from them. The nodes are no longer current, and the run deletes them. For a
node with no data, the delete writes the state `gone` and nothing else.

A user can also start a delete for a node with no data.

## Witness

The examples of this page are the witness. A test checks each example against its
model. The mock has no clear.

```
uv run pytest tests/test_documents.py
```
