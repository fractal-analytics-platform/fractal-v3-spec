# Server

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/run/common.py) | every version | `RunRequest` | [`run-request`](../schemas/run-request.schema.json) |

The records are shapes of the [node](node.md) chapter and of the
[records of a run](run-records.md). The scan request, `ScanRequest`, and the scan
result, `ScanResult`, are shapes of the page [scan](scan.md). The workflow, `Workflow`, is a shape of the
[workflow](workflow.md) chapter. The manifest, `Manifest`, is a shape of the
[task package](task-package.md).

## Purpose

The server is the service that a user works with. A user registers a dataset,
writes the workflow of the dataset and starts a run, each with a request to the server.
The server stores in its database what must stay from one run to the next.

The server holds no logic of a run. The engine decides which jobs run, which nodes a
run deletes and how a run ends, see [run](run.md). With this split, the same engine
works with the Fractal server and with an application on one machine.

The implementer of the server, or of an application, implements this chapter. This
chapter defines what the server stores, the requests and the run request. This chapter
does not define the transport of a request, the accounts or the rights of a user.

## Mechanism

### What the server receives and what the server stores

The server receives requests from a user. For a request, the server writes in its
database, requests a result from the engine, or starts a process through a runner.

The server stores six kinds of data in its database:

- one dataset record for each dataset,
- one workflow for each dataset,
- the manifest of each registered task package, at each version,
- the node records,
- the job line of each applied job and of each probe,
- the records of a run and of a probe.

A dataset has one workflow, and a workflow is for one dataset. So a request names a
dataset, and the server finds the workflow from the dataset.

### How the server reaches the disk

The server opens no file of the dataset. Only a process at the place of the dataset
opens a file, and the server can be at another place.

Each operation that needs the disk is a system task. A dataset is at one place, and
each place has one runner. The server starts a system task through that runner, see
[runner](runner.md).

### The requests

| request | what the server does |
| --- | --- |
| register a dataset | Creates the dataset record and starts a sync. See "Register a dataset". |
| register a task package | Stores the manifest. |
| write the workflow | Stores the workflow as the user sends it. The server checks it at a run request. |
| preview, selection counts | Requests the result from the engine, and changes nothing. See [run](run.md) and [selection](selection.md). |
| scan | Gives the scan request an id, starts a probe of each scan that it names, and returns the scan results. See [scan](scan.md). |
| start a run | Creates the run record and starts the loop. See "Start a run". |
| stop a run | Tells the loop to cancel. See [runner](runner.md). |
| delete nodes | Starts the delete. See [delete](delete.md). |
| sync | Starts the sync. See [sync](sync.md). |

Four requests change a dataset: a run, a scan, a delete that a user starts and a sync.
Only one of them works on a dataset at one time. The server refuses each of the four
while a run record of the dataset is `active`, while a probe runs, or while a delete or
a sync runs that a user started. How the server guards this rule is for the implementer
of the server. The probe record says if a probe runs, see
[records of a run](run-records.md).

The server accepts a new workflow while a run is active. The workflow is only in the
database, and the active run uses its own copy, see "Start a run".

### Register a dataset

A user sends a name, a folder and an OME-Zarr version. The name of a dataset is
unique in a database, because the records of a run name a dataset by its name.

The server does three actions.

1. The server creates the dataset record.
2. The server creates a workflow with no step.
3. The server starts a [sync](sync.md).

What the sync finds depends on the folder. The folder is in one of three states.

- **The folder has no document of the dataset.** The sync writes the document. The
  dataset is empty. The user writes a workflow with a scan, and sends a scan request
  before the first run (W1).
- **The folder has a dataset of Fractal.** The sync returns the node records.
- **The folder has OME-Zarr data that no job created.** A node enters the database only
  through a job. So the framework does not know the data, and the data is not a node.

With another workflow, the next run deletes each node that the workflow does not
require. So the user provides the workflow that created the nodes. The preview names the
nodes that a run deletes, see [run](run.md).

### Start a run

A run request names the dataset.

```json
{"dataset": "screen"}
```

A run is always for the whole dataset. The workflow says which nodes a step works on,
with its selections, see [workflow](workflow.md).

The server refuses a run request in six cases:

- another request changes the dataset, see "The requests",
- the `Workflow` model does not accept the workflow,
- a step names a task that no registered manifest has for the OME-Zarr version of the
  dataset,
- an entry of `from` names an output that its task or its scan task does not declare,
  see [selection](selection.md),
- a parameter value of a step does not follow the JSON Schema of its task (T4),
- a scan of the workflow has not probed since its id, its scan task, the version or
  its parameters changed, see [scan](scan.md).

The engine checks a parameter value that is filled as a template for each job, see
[task](task.md).

A run starts no probe. So the user sends a scan request after each change of a scan,
and then the run request.

When the server accepts the run request, the server does two actions.

1. The server creates the run record. The run record holds the run request and a copy of
   the workflow.
2. The server starts the loop.

The run uses the copy of the workflow from its start to its end, also when a user
writes a new workflow in that time.

The copy stays in the run record. So a user can read later which steps and which
parameters a run had.

### The server fails during a run

The records of a run are in the database, and the engine holds no state of its own.
When the server starts again, no loop holds the active run. The server ends that run as
`stopped` when each of its jobs has ended. The next run continues the work, see
[records of a run](run-records.md).

## Witness

The example of the run request is the witness. A test checks it against the
`RunRequest` model.

```
uv run pytest tests/test_documents.py
```
