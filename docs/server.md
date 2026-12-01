# Server

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/run/common.py) | every version | `RunRequest` | [`run-request`](../schemas/run-request.schema.json) |

The records are shapes of the [node](node.md) chapter and of the
[records of a run](run-records.md). The workflow, `Workflow`, is a shape of the
[workflow](workflow.md) chapter. The manifest, `Manifest`, is a shape of the
[task package](task-package.md).

## Purpose

A person works with Fractal through the server: the person registers a dataset, writes
its workflow and starts a run. The server keeps what must stay between two runs. The
server holds no logic of a run, so one engine serves the Fractal server and an
application on one machine.

This chapter defines what the server keeps, the requests and the run request. It does
not define the transport of a request, the users or the rights of a user.

## Mechanism

### What the server keeps

The server keeps five things in its database:

- one dataset record for each dataset,
- one workflow for each dataset,
- the manifest of each registered task package, at each version,
- the node records,
- the records of a run.

A dataset has one workflow, and a workflow is for one dataset (principle 1). So a
request names a dataset and never a workflow.

The server opens no file of the dataset (principle 6). Each operation that needs the
disk is a system task. The server starts it through the runner of the place of the
dataset, see [runner](runner.md).

### The registration of a dataset

A person gives a name, a folder and an OME-Zarr version. The name of a dataset is
unique in a database, because the records of a run name a dataset by its name. The
server makes the dataset record and a workflow with no step, and starts a
[sync](sync.md). The folder is in one of three states.

- **The folder has no document of the dataset.** The sync writes the document. The
  dataset is empty, and the first step of the workflow is a converter (W1).
- **The folder has a dataset of Fractal.** The sync gives the node records. The person
  gives the workflow that made the nodes. With another workflow, the next run deletes
  the nodes that the workflow does not ask for, and the preview names them.
- **The folder has OME-Zarr data that no job made.** Fractal does not know the data,
  and the data is not a node (principle 8).

### The requests

| request | what the server does |
| --- | --- |
| register a dataset | See above. |
| register a task package | Keeps the manifest. |
| write the workflow | Keeps the workflow, when the `Workflow` model accepts it. |
| preview, selection counts | Asks the engine, and changes nothing. See [run](run.md) and [selection](selection.md). |
| start a run | See below. |
| stop a run | Tells the loop to cancel. See [runner](runner.md). |
| delete nodes | See [delete](delete.md). |
| keep a node, remove a kept mark | Starts the keep. See [node](node.md). |
| sync | Starts the sync. See [sync](sync.md). |

The last three requests change the disk outside a run. The server refuses each of them
while a run record of the dataset is `active`.

The server never refuses a new workflow because a run is active. A new workflow changes
nothing on disk. Only a run changes the dataset.

### The run request

A run request names the dataset. A run request can also name the converter steps that
run again, see [converter](converter.md).

```json
{"dataset": "screen", "again": []}
```

A run request names no part of the dataset. A run is always for the whole dataset, and
the workflow says which nodes a step works on, with its selections and its arms. See
[workflow](workflow.md).

The server refuses a run request in three cases:

- a run record of the dataset is `active`,
- a step names a task that no registered manifest has for the OME-Zarr version of the
  dataset,
- `again` names a step that is not a converter step of the workflow.

Then the server makes the run record and starts the loop. The run record holds the run
request and a copy of the workflow. The run uses the copy, so a new workflow changes
nothing for a run that started. The copy stays in the run record. So a person can read
later which steps and which parameters a run had.

## Witness

The example of the run request is the witness. A test checks it against the
`RunRequest` model. The mock has no server: the loop of the mock keeps the records in
memory.

```
uv run pytest tests/test_documents.py
```
