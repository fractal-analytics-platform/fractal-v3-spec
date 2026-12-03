# Bury

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/bury/common.py) | every version | `Graveyard` | [`graveyard`](../schemas/graveyard.schema.json) |
| | | `BuryResult` | [`bury-result`](../schemas/bury-result.schema.json) |

The field `temporary` of a step is a shape of the [workflow](workflow.md) chapter. The
field `buried` of a node record is a shape of the [node](node.md) chapter.

## Purpose

A user marks a step as temporary: its nodes are only for later steps, and the user
wants the disk space back (W8). A delete cannot serve this. The next run creates the
job of an absent node again, and a run deletes what a job created from a deleted node.

This chapter defines the temporary step, the buried node, the graveyard, the system
task bury and the refill.

The implementer of the bury implements this chapter. The implementer of the engine
follows the sections "Which nodes a run buries", "When a run buries" and "A job that
takes a buried node".

## Mechanism

### The temporary step

A step can say `temporary: true`. Then a run buries the nodes of the step when the run
is complete.

With this mark, the user states one fact: the task of the step creates the same data
when it runs again with the same provenance. The framework does not check this fact. A
node that a job created from a buried node stays, also after a refill creates the buried
node again.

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
      "hash": "1e13cc16d6331a36d92eb638e6c30da5797491dd2fc324148660f9c73a9e5195",
      "promise": "table",
      "key": null,
      "provenance": {
        "scheme": 1,
        "task": {"package": "example-tasks", "name": "measure", "version": "1.0.0"},
        "parameters": {},
        "primary": {
          "name": "image",
          "node": "7713964a0a8d82d2dce59414a38537bced4046fa8f3d0987b15025237c303a8c"
        },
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
[sync](sync.md) reads the graveyard and returns the buried node records again.

A node is a record and its data, see principle 10 of the [overview](README.md). A node
exists and is current by its record. The bury removes the data and leaves the record.
So the rules of every node hold for a buried node:

- The engine creates no job while a buried node with the provenance of the job exists.
- A selection selects a buried node as it selects any node.
- A node that a job created from a buried node stays current.

### Which nodes a run buries

The engine names the nodes to bury from the records. The nodes to bury start with the
nodes of each temporary step. Then the engine adds nodes until it finds no more:

- each node inside a node to bury, because the bury removes the folder of a node
  with the nodes inside,
- each other node of a job that has a node to bury, because a refill creates every
  node of a job again.

The engine buries no node of a frozen job, no kept node, and no node that holds one of
them. When one node of a job stays, every node of the job stays.

In 0.5, a temporary step that creates images also buries what later steps put inside
these images. A label and a table are inside their image in 0.5.

### When a run buries

The loop starts the bury after the last step, and only when the run is complete. Then
every job that needs the nodes ran. After an incomplete run the loop starts no bury, so
the next run finds its inputs.

The loop writes the nodes to bury in the database before the bury starts, as a stored
delete with `bury: true`. A later run finishes a bury that stopped, as it finishes a
delete. See [records of a run](run-records.md).

### The bury

The bury is a system task. The bury receives the dataset record, the node records and
the node references of the nodes to bury. Before the bury buries a node, the bury reads
the kept marks on disk, as the [delete](delete.md) does. When the bury finds a kept
mark, it buries no node. The server writes the kept mark in its node record, and the
engine names the nodes again.

For each node, the bury does three steps.

1. **Graveyard.** The bury writes the node record in the graveyard.
2. **List.** The bury removes the node from the list of the node that holds it, with
   the rule of the delete for the OME-Zarr version.
3. **Folder.** The bury removes the folder of the node.

The graveyard comes first. So when a bury stops in the middle, the graveyard or a list
names each node. The bury does nothing for a node that is buried already, so it can run
again with the same nodes to bury.

The bury result names the nodes that are buried and the kept nodes that the bury found.
The server marks the node record of each buried node, in one write.

### A job that takes a buried node

A job of a plan can take a buried node, for example after the user changes a parameter
of a later step. A job needs the data of each node that it takes. So the engine first
creates the job of the buried node again. This job is a refill.

A refill is a job like any other. The engine creates a refill from the buried node
record alone. The buried node record holds the provenance, and the provenance holds the
step, the task, the values of the parameters and the inputs. The new data has the
provenance of the buried node, so no other record changes.

When an input of the refill is a buried node, that node gets a refill first. The plan
names the refills in the order of the steps.

The loop runs the refills before the jobs of the plan. The loop runs the refills of one
step, then their apply, and then the refills of the next step. For a changeset of a
refill, the [apply](apply.md) lists the node again and removes its node record from the
graveyard. The apply result names the node record with no `buried`.

A refill has its provenance in the buried node record, and its inputs come from steps
that have ended in this run. So a run never returns to the plan of an earlier step.

- A refill that fails is a failed job. The node stays buried, a job that takes the node
  has a blocked candidate, and the run is incomplete.
- A refill creates every node of its job again, also the nodes that no job of the plan
  takes.
- The next complete run buries the nodes again.

### A buried node that is not current

A buried node is current by the rule of every node, see [run](run.md).

The user who changes a parameter of a temporary step loses its buried nodes and each
node that a job created from them. The buried nodes are no longer current, and the run
deletes them with these nodes. For a buried node, the delete removes the node record
from the graveyard and nothing else.

A user can also start a delete for a buried node.

## Witness

The example of the graveyard is the witness. A test checks it against the `Graveyard`
model. The mock has no bury and no refill.

```
uv run pytest tests/test_documents.py
```
