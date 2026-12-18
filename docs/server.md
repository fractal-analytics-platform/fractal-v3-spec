# Server

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/run/common.py) | every version | `RunRequest` | [`run-request`](../schemas/run-request.schema.json) |

The [records](glossary.md#record) are shapes of the [node](node.md) [chapter](glossary.md#chapter) and of the
[records of a run](run-records.md). The [scan request](glossary.md#scan-request), `ScanRequest`, and the [scan
result](glossary.md#scan-result), `ScanResult`, are shapes of the page [scan](scan.md). The [workflow](glossary.md#workflow), `Workflow`, is a shape of the
[workflow](workflow.md) chapter. The [manifest](glossary.md#manifest), `Manifest`, is a shape of the
[task package](task-package.md).

## Purpose

The [server](glossary.md#server) is the service that a [user](glossary.md#user) works with. A user registers a [dataset](glossary.md#dataset),
writes the [workflow](glossary.md#workflow) of the dataset and starts a [run](glossary.md#run), each with a request to the server.
The server stores in its [database](glossary.md#database) what must stay from one run to the next.

The server holds no logic of a run. The [engine](glossary.md#engine) decides which [jobs](glossary.md#job) run, which [nodes](glossary.md#node) a
run deletes and how a run ends, see [run](run.md). With this split, the same engine
works with the Fractal server and with an [application](glossary.md#application) on one machine.

The implementer of the server, or of an application, implements this [chapter](glossary.md#chapter). This
chapter defines what the server stores, the requests and the [run request](glossary.md#run-request). This chapter
does not define the transport of a request, the accounts or the rights of a user.

## Mechanism

### What the server receives and what the server stores

The [server](glossary.md#server) receives requests from a [user](glossary.md#user). For a request, the server writes in its
[database](glossary.md#database), requests a result from the [engine](glossary.md#engine), or starts a process through a [runner](glossary.md#runner).

The server stores six kinds of data in its database:

- one [dataset record](glossary.md#dataset-record) for each [dataset](glossary.md#dataset),
- one [workflow](glossary.md#workflow) for each dataset,
- the [manifest](glossary.md#manifest) of each registered [task package](glossary.md#task-package), at each version,
- the [node records](glossary.md#node-record),
- the [job line](glossary.md#job-line) of each [applied job](glossary.md#applied-job) and of each [probe](glossary.md#probe),
- the [records](glossary.md#record) of a [run](glossary.md#run) and of a probe.

A dataset has one workflow, and a workflow is for one dataset. So a request names a
dataset, and the server finds the workflow from the dataset.

### How the server reaches the disk

The [server](glossary.md#server) opens no file of the [dataset](glossary.md#dataset). Only a process at the [place](glossary.md#place) of the dataset
opens a file, and the server can be at another place.

Each operation that needs the disk is a [system task](glossary.md#system-task). A dataset is at one place, and
each place has one [runner](glossary.md#runner). The server starts a system task through that runner, see
[runner](runner.md).

The [loop](glossary.md#loop) starts a system task in a [run](glossary.md#run), and the server starts a system task for a
request. The runner does the same for each system task. The table states what the loop
and the server do for each one.

| system task | started by | can start when | stored before the start | write of the result |
| --- | --- | --- | --- | --- |
| [apply](glossary.md#apply) of [jobs](glossary.md#job) of a run (`ApplyInput`, `ApplyResult`) | the loop, and the server before a delete of a [user](glossary.md#user) | each job of the set is `done`, and no other system task runs on the dataset | the entry `to_apply` in each [job record](glossary.md#job-record) | "end an apply" |
| apply of a [probe](glossary.md#probe) (`ApplyInput`, `ApplyResult`) | the server | the job of the probe is `done`, and no other system task runs on the dataset | the [probe record](glossary.md#probe-record) | one write stores the [node records](glossary.md#node-record), the [job line](glossary.md#job-line) and the [scan result](glossary.md#scan-result), and writes `applied` or `refused` in the probe record |
| [delete](glossary.md#delete) of a run (`DeleteInput`, `DeleteResult`) | the loop | no job runs, no apply runs and no [job result](glossary.md#job-result) waits | the [stored delete](glossary.md#stored-delete), with the id of the run | "end a delete" |
| delete of a user (`DeleteInput`, `DeleteResult`) | the server | no other request changes the dataset, and no job result waits | the stored delete, with no id of a run | as "end a delete", with no [run record](glossary.md#run-record) |
| [clear](glossary.md#clear) (`ClearInput`, `ClearResult`) | the loop | as the delete of a run, and after each delete | the stored delete, with `system_task: "clear"` | "end a clear" |
| [sync](glossary.md#sync) (`SyncInput`, `SyncResult`) | the server | no other request changes the dataset | nothing | the server replaces what it stores about the dataset |

The writes with a name are in [records of a run](run-records.md). The loop does them
in a run. The server does the same write for a system task that the server starts.
Each row follows the [chapter](glossary.md#chapter) of its system task: [apply](apply.md), [delete](delete.md),
[clear](clear.md), [sync](sync.md) and, for a probe, [scan](scan.md).

The apply, the delete and the clear can run again with the same input. The loop or
the server starts one of them again when the server did not get its result. For one
dataset, the runner starts a system task only after each earlier system task has ended,
see [runner](runner.md).

### The requests

| request | what the server does |
| --- | --- |
| register a [dataset](glossary.md#dataset) | Creates the [dataset record](glossary.md#dataset-record) and starts a [sync](glossary.md#sync). See "Register a dataset". |
| register a [task package](glossary.md#task-package) | Stores the [manifest](glossary.md#manifest). |
| write the [workflow](glossary.md#workflow) | Stores the workflow as the [user](glossary.md#user) sends it. The [server](glossary.md#server) checks it at a [run request](glossary.md#run-request). |
| [preview](glossary.md#preview), [selection counts](glossary.md#selection-counts) | Requests the result from the [engine](glossary.md#engine), and changes nothing. See [run](run.md) and [selection](selection.md). |
| scan | Gives the [scan request](glossary.md#scan-request) an id, starts a [probe](glossary.md#probe) of each [scan](glossary.md#scan) that it names, and returns the [scan results](glossary.md#scan-result). See [scan](scan.md). |
| start a [run](glossary.md#run) | Creates the [run record](glossary.md#run-record) and starts the [loop](glossary.md#loop). See "Start a run". |
| stop a run | Tells the loop to cancel. See [runner](runner.md). |
| delete [nodes](glossary.md#node) | Starts the [delete](glossary.md#delete). See [delete](delete.md). |
| sync | Starts the sync. See [sync](sync.md). |

Four requests change a dataset: a run, a scan, a delete that a user starts and a sync.
Only one of them works on a dataset at one time. The server refuses each of the four
while a run record of the dataset is `active`, while a probe runs, or while a delete or
a sync runs that a user started. How the server guards this rule is for the implementer
of the server. The [probe record](glossary.md#probe-record) says if a probe runs, see
[records of a run](run-records.md).

A run that stops can leave a [waiting job result](glossary.md#waiting-job-result): a [job](glossary.md#job) ended, and the run ended
before the [apply](glossary.md#apply) of the job. No run is active then, and the server accepts a delete
that a user starts. Before that delete, the server starts the apply on each waiting job
result of the dataset, as the next run does. The [records](glossary.md#record) do not hold the nodes of a
waiting job result, so the delete cannot name them before that apply. When the apply
fails, the server does not start the delete. See [records of a run](run-records.md).

The server accepts a new workflow while a run is active. The workflow is only in the
[database](glossary.md#database), and the active run uses its own copy, see "Start a run".

### Register a dataset

A [user](glossary.md#user) sends a name, a folder and an OME-Zarr version. The name of a [dataset](glossary.md#dataset) is
unique in a [database](glossary.md#database), because the [records](glossary.md#record) of a [run](glossary.md#run) name a dataset by its name.

The [server](glossary.md#server) does three actions.

1. The server creates the [dataset record](glossary.md#dataset-record).
2. The server creates a [workflow](glossary.md#workflow) with no [step](glossary.md#step).
3. The server starts a [sync](sync.md).

What the [sync](glossary.md#sync) finds depends on the folder. The folder is in one of three states.

- **The folder has no document of the dataset.** The sync writes the [document](glossary.md#document). The
  dataset is empty. The user writes a workflow with a [scan](glossary.md#scan), and sends a [scan request](glossary.md#scan-request)
  before the first run (W1).
- **The folder has a dataset of Fractal.** The sync returns the [node records](glossary.md#node-record).
- **The folder has OME-Zarr data that no job created.** A [node](glossary.md#node) enters the database only
  through a [job](glossary.md#job). So the [framework](glossary.md#framework) does not know the data, and the data is not a node.

With another workflow, the next run deletes each node that the workflow does not
require. So the user provides the workflow that created the nodes. The [preview](glossary.md#preview) names the
nodes that a run deletes, see [run](run.md).

### Start a run

A [run request](glossary.md#run-request) names the [dataset](glossary.md#dataset).

```json
{"dataset": "screen"}
```

A [run](glossary.md#run) is always for the whole dataset. The [workflow](glossary.md#workflow) says which [nodes](glossary.md#node) a [step](glossary.md#step) works on,
with its [selections](glossary.md#selection), see [workflow](workflow.md).

The [server](glossary.md#server) refuses a run request in six cases:

- another request changes the dataset, see "The requests",
- the `Workflow` model does not accept the workflow,
- a step names a [task](glossary.md#task) that no registered [manifest](glossary.md#manifest) has for the OME-Zarr version of the
  dataset,
- an entry of `from` names an [output](glossary.md#output) that its task or its [scan task](glossary.md#scan-task) does not declare,
  see [selection](selection.md),
- a [parameter](glossary.md#parameter) value of a step does not follow the JSON Schema of its task (T4),
- a [scan](glossary.md#scan) of the workflow has not probed since its id, its scan task, the version or
  its parameters changed, see [scan](scan.md).

The [engine](glossary.md#engine) checks a parameter value that is filled as a [template](glossary.md#template) for each [job](glossary.md#job), see
[task](task.md).

A run starts no [probe](glossary.md#probe). So the [user](glossary.md#user) sends a [scan request](glossary.md#scan-request) after each change of a scan,
and then the run request.

When the server accepts the run request, the server does two actions.

1. The server creates the [run record](glossary.md#run-record). The run record holds the name of the [dataset](glossary.md#dataset) and a copy
   of the workflow.
2. The server starts the [loop](glossary.md#loop).

The run uses the copy of the workflow from its start to its end, also when a user
writes a new workflow in that time.

The copy stays in the run record. So a user can read later which steps and which
parameters a run had.

### The server fails during a run

The [records](glossary.md#record) of a [run](glossary.md#run) are in the [database](glossary.md#database), and the [engine](glossary.md#engine) holds no state of its own.
When the [server](glossary.md#server) starts again, no [loop](glossary.md#loop) holds the active run. The server ends that run as
`stopped` when each of its [jobs](glossary.md#job) has ended. The next run continues the work, see
[records of a run](run-records.md).

## Examples

A test checks the example of the [run request](glossary.md#run-request) against the `RunRequest` model.

```
uv run pytest tests/test_documents.py
```
