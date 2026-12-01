# The converter

This page is a part of the [task](task.md) chapter. The field `converter` of the
task definition and the field `again` of the job are shapes of that chapter. The run
request, `RunRequest`, is a shape of the [server](server.md) chapter.

## Purpose

A user starts with an empty dataset, and the data is in another place (W1). A task
developer writes a task that creates a whole tree of nodes from that data (T3). Later the
data grows, and the user wants only the new nodes (WD3).

This page defines the converter and the converter that runs again. A task developer
uses this page to write a converter. The implementers of the engine and of the harness
use the section "A converter that runs again".

## Mechanism

### The converter

A converter is a task that creates nodes from data outside the dataset. The task
definition of a converter says `converter: true`. A converter is a step like any other,
with three differences:

- The primary node argument of a converter accepts a `collection`, and the primary
  selection of the step is `dataset`. So the step has one job.
- A parameter names the data, for example the folder of a microscope.
- A converter creates a tree of nodes, for example a plate, its wells and their images,
  and returns one changeset for each node. See [changeset](changeset.md).

The engine cannot see the data outside the dataset. The provenance of the job holds the
values of the parameters, and not the content of the folder that a parameter names.

### A converter that runs again

The data can grow after the converter ran, for example with new wells. The job has
the same provenance, and nodes with this provenance exist. So no run creates the job
again.

A run request can name converter steps in `again`. For a named step, the engine creates
the job also when a node with its provenance exists. The job has `again: true`.

```json
{"dataset": "screen", "again": ["convert"]}
```

Every task reads the list of the node that a new node goes inside, before it writes at
the folder of the new node. See the contract in [task](task.md). A converter differs
from another task when the node exists:

- **The list does not name the node.** The converter writes the node and returns a
  changeset, as every task does.
- **The list names the node.** The node exists. The converter leaves the node as it is
  and returns no changeset for it. Another task ends with an error.
- **The graveyard names the node.** The node is a buried node, and exists by its record.
  The converter leaves the node as it is and returns no changeset for it. See
  [bury](bury.md).

So a converter that runs again creates only the nodes that are absent. Each new node gets
the provenance of the job and a new job mark. The provenance is the same as the
provenance of the older nodes. When the data did not grow, the task output has no
changeset. The harness accepts an empty task output only for a job with `again: true`.

A converter removes nothing. A node stays when its data outside the dataset no longer
exists.

The later steps then work on the new nodes. The plans of the later steps come after the
apply, and the engine creates only the jobs that have no node: the jobs of the new
images. The engine creates
a job that takes a list of nodes again when the list grows, as in every run.

A new value of a parameter or a new version of the converter deletes nodes. Then the
nodes of the converter are no longer current. The run deletes them, with each node that
a job created from them, and creates them again, see [run](run.md).

## Witness

The example of this page is the witness. A test checks it against the `RunRequest`
model. The mock has no converter: the witnesses of the [node](node.md) chapter write
the nodes of a `convert` step directly on disk.

```
uv run pytest tests/test_documents.py
```
