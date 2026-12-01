# Bury

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/bury/common.py) | every version | `Graveyard` | [`graveyard`](../schemas/graveyard.schema.json) |
| | | `BuryResult` | [`bury-result`](../schemas/bury-result.schema.json) |

The field `temporary` of a step is a shape of the [workflow](workflow.md) chapter. The
field `buried` of a node record is a shape of the [node](node.md) chapter.

## Purpose

A user marks a step as temporary: its nodes are only for later steps, and the user
wants the disk space back (W8). A delete cannot serve this. A node that is absent makes
its job again in the next run, and a run deletes what a job made from a deleted node.

This chapter defines the temporary step, the buried node, the graveyard, the system
task bury and the refill.

## Mechanism

### The temporary step

A step can say `temporary: true`. Then a run buries the nodes of the step when the run
is complete.

With this mark, the user states one thing: the task of the step gives the same data
when it runs again with the same provenance. Fractal does not check this. A node that a
job made from a buried node stays, also after the buried node is made again.

### The buried node

A buried node has a node record and no data on disk. The bury removes the node from its
list, removes its folder, and writes its node record in the graveyard. The graveyard is
one file of Fractal in the dataset:

```
fractal/graveyard.json
```

```json
{
  "records": [
    {
      "path": "plate.zarr/A/1/0/tables/raw",
      "type": "table",
      "name": "raw",
      "parent": {"path": "plate.zarr/A/1/0"},
      "fractal": {"role": "table", "values": {}},
      "provenance": {
        "step": "measure",
        "task": {"package": "example-tasks", "name": "measure", "version": "1.0.0"},
        "parameters": {},
        "primary": {"name": "image", "node": {"path": "plate.zarr/A/1/0"}},
        "secondary": {}
      },
      "job_mark": {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02"
      },
      "buried": true
    }
  ]
}
```

No list names a buried node, so the dataset stays valid OME-Zarr, and a reader finds no
node without data. The graveyard is on disk, so the disk stays authoritative: the
[sync](sync.md) reads the graveyard and gives the buried node records again.

For the engine, a buried node exists.

- The engine makes no job while a buried node with the provenance of the job exists.
- A selection gives a buried node as it gives any node.
- A node that a job made from a buried node stays valid.

### Which nodes a run buries

The engine gives the list of the bury from the records. The list starts with the nodes
of each temporary step. Then the engine adds nodes until it finds no more:

- each node inside a node of the list, because the bury removes the folder of a node
  with the nodes inside,
- each other node of a job that has a node in the list, because a refill makes every
  node of a job again.

The engine buries no node of a frozen job, no kept node, and no node that holds one of
them. When one node of a job stays, every node of the job stays.

In 0.5 a label and a table are inside their image. So a temporary step that makes
images also buries what later steps put inside these images.

### When a run buries

The loop starts the bury after the last step, and only when the run is complete. Then
every job that needs the nodes ran. After an incomplete run nothing is buried, so the next run finds its inputs.

The loop writes the list in the database before the bury starts, as a stored delete
with `bury: true`. A later run finishes a bury that stopped, as it finishes a delete.
See [records of a run](run-records.md).

### The bury

The bury is a system task. It receives the dataset record, the node records and the
node references of the list. Before it buries a node, it reads the kept marks on disk,
as the [delete](delete.md) does. When the bury finds a kept mark, it buries no node.
The server writes the kept mark in its node record, and the engine makes a new list.

For each node, the bury does three things.

1. **Graveyard.** The bury writes the node record in the graveyard.
2. **List.** The bury removes the node from the list of the node that holds it, with
   the rule of the delete for the OME-Zarr version.
3. **Folder.** The bury removes the folder of the node.

The graveyard comes first. So when a bury stops in the middle, the graveyard or a list
names each node. The bury does nothing for a node that is buried already, so it can run
again with the same list.

The bury result names the nodes that are buried and the kept nodes that the bury found.
The server marks the node record of each buried node, in one write.

### The refill

A job of a plan can take a buried node, for example after the user changes a parameter
of a later step. The job cannot read a node with no data. So the engine makes the job
of the buried node again. This job is a refill.

A refill needs no plan of its step. The buried node record holds the provenance, and
the provenance holds the step, the task, the values of the parameters and the inputs.
When an input of the refill is a buried node, that node gets a refill first. The plan
names the refills in the order of the steps.

The loop runs the refills of a plan and their apply before the jobs of the plan. For a
changeset of a refill, the [apply](apply.md) lists the node again and removes its node
record from the graveyard. The apply result gives the node record with no `buried`.

So a run never returns to the plan of an earlier step. The inputs of a refill come from
steps that are over in this run.

- A refill that fails leaves the node buried. A job that takes the node is a blocked
  job.
- A refill makes every node of its job again, also the nodes that no job of the plan
  takes.
- The next complete run buries the nodes again.

### A buried node that is not valid

A buried node is valid by the rule of every node, see [run](run.md). When the user
changes a parameter of a temporary step, its buried nodes are no longer valid. The run
deletes them, with each node that a job made from them. For a buried node, the delete
removes the node record from the graveyard and nothing else.

A person can also start a delete for a buried node.

## Witness

The example of the graveyard is the witness. A test checks it against the `Graveyard`
model. The mock has no bury and no refill.

```
uv run pytest tests/test_documents.py
```
