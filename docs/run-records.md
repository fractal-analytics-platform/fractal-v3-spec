# The records of a run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`db.py`](../src/fractal_spec/models/run/db.py) | the server only | `RunRecord` | [`run-record`](../schemas/run-record.schema.json) |
| | | `JobRecord` | [`job-record`](../schemas/job-record.schema.json) |
| | | `ProbeRecord` | [`probe-record`](../schemas/probe-record.schema.json) |
| | | `StoredDelete` | [`stored-delete`](../schemas/stored-delete.schema.json) |

This page is a part of the [run](run.md) [chapter](glossary.md#chapter). The counts of a [step](glossary.md#step), `StepCounts`,
are a shape of that chapter. The [job line](glossary.md#job-line), `JobLine`, is a shape of the
[ledger](ledger.md) chapter.

## Purpose

A [run](glossary.md#run) can stop in the middle: the [server](glossary.md#server) fails, or a [user](glossary.md#user) stops the run. The next run
must lose no [job](glossary.md#job) that ended, and must leave no [delete](glossary.md#delete) half done.

The [engine](glossary.md#engine) holds no state of its own. So the [loop](glossary.md#loop) of the engine can run in the server,
in another [place](glossary.md#place), or in a test.

This page defines the [records](glossary.md#record) that the server stores in the [database](glossary.md#database) for a run and for
a [probe](glossary.md#probe), and what the loop reads and writes. The implementer of the server and the
implementer of the loop of the engine implement this page.

## Mechanism

### The records

- **The run record.** The [run record](glossary.md#run-record) has the id of the [run](glossary.md#run), the name of the [dataset](glossary.md#dataset)
  and a copy of the [workflow](glossary.md#workflow). The run record also has the state of the
  run, the number of [nodes](glossary.md#node) that the [delete](glossary.md#delete) removed, and the counts of each [step](glossary.md#step). The
  copy of the workflow says which [parameters](glossary.md#parameter) the run had, also after the [user](glossary.md#user) changes
  the workflow. The state is `active` while the run has not ended. Then the state is
  the [end state](glossary.md#end-state): `complete`, `incomplete` or `stopped`.
- **The job record.** The [job record](glossary.md#job-record) has the id of the run, the id of the [job](glossary.md#job), the [hash](glossary.md#hash)
  of the job, the step, the primary node, and the state of the record. The state is
  `submitted`, `running`, `failed`, `done`, `refused` or `applied`. A [failed job](glossary.md#failed-job) has
  its [error text](glossary.md#error-text). `done` means that the [job result](glossary.md#job-result) waits for its [apply](glossary.md#apply).
  `applied` and `refused` say what the apply did with the job result. Until that apply,
  the job record holds the entry of the apply input for the job, `to_apply`.
- **The probe record.** The [probe record](glossary.md#probe-record) is the [record](glossary.md#record) of one [probe](glossary.md#probe). See "The records
  of a probe".
- **The stored delete.** The [stored delete](glossary.md#stored-delete) has the name of the dataset and the nodes to
  delete. The stored delete of a run has the id of the run. A delete that a user
  starts has none, see [delete](delete.md). The nodes of a [clear](glossary.md#clear) are a stored delete
  with `system_task: "clear"`, see [clear](clear.md).

The [server](glossary.md#server) also stores the [job line](glossary.md#job-line) of each [applied job](glossary.md#applied-job), as the [ledger](glossary.md#ledger) holds it. The
job line holds the hash of the job and the hash of each node that the job created. A
job that created no node has only this record. The server stores the job line of each
probe in the same way. The job lines of a [scan](glossary.md#scan) give its [list](glossary.md#list-of-a-scan) and its last probe.

A run record and a job record each have two times: the start and the end. The times are
for a user. The [engine](glossary.md#engine) compares no time, because the [framework](glossary.md#framework) compares only hashes
(principle 9).

The engine creates a job from the [node records](glossary.md#node-record) and the applied jobs only, see
[run](run.md). A job record states what a job does now, for a user. The job records
also name the jobs that the run started, and the job results that wait for an apply.

### What the loop reads

The [loop](glossary.md#loop) has nine reads.

| read | takes | returns |
| --- | --- | --- |
| the [run record](glossary.md#run-record) | the id of the [run](glossary.md#run) | the `RunRecord`, with the name of the dataset and the copy of the [workflow](glossary.md#workflow) |
| the [dataset record](glossary.md#dataset-record) | the name of the [dataset](glossary.md#dataset) | the `DatasetRecord` |
| the [task definitions](glossary.md#task-definition) | each [task](glossary.md#task) that the workflow names | one `TaskDefinition` for each task |
| the [node records](glossary.md#node-record) | the name of the dataset | each `NodeRecord` of the dataset |
| the [applied jobs](glossary.md#applied-job) | the name of the dataset | the [hash](glossary.md#hash) of each applied job whose [nodes](glossary.md#node) all exist |
| the [lists](glossary.md#list-of-a-scan) of the [scans](glossary.md#scan) | the name of the dataset | the list of each scan, from the [job lines](glossary.md#job-line) of its [probes](glossary.md#probe) |
| the [stored delete](glossary.md#stored-delete) | the name of the dataset | the `StoredDelete`, or nothing |
| the [job records](glossary.md#job-record) | the id of the run | each `JobRecord` of the run |
| the [waiting job results](glossary.md#waiting-job-result) | the name of the dataset | each `JobRecord` of the dataset that is `done` |

The loop uses the copy of the workflow in the run record from the start of the run to
its end, see [server](server.md).

The waiting job results are of every run of the dataset. A run that stops can leave a
waiting job result, and the next run reads it, see "A run that stops".

### What the loop writes

Each write is one whole operation of the [database](glossary.md#database), because the [engine](glossary.md#engine) opens no
transaction. The [server](glossary.md#server) creates the [run record](glossary.md#run-record) before the [loop](glossary.md#loop) starts, with the state
`active` and the time of the start. The loop has eight writes.

| write | takes | what the one operation does |
| --- | --- | --- |
| store a delete | a `StoredDelete` | stores the [stored delete](glossary.md#stored-delete) |
| end a delete | the name of the [dataset](glossary.md#dataset), the id of the [run](glossary.md#run), the `DeleteResult` | removes the [node record](glossary.md#node-record) of each removed [node](glossary.md#node) and the [job line](glossary.md#job-line) of each [job](glossary.md#job) that is no longer applied, removes the stored delete, and adds the number of removed nodes to the run record |
| end a clear | the name of the dataset, the `ClearResult` | sets the state `no_data` in the node record of each cleared node, and removes the stored delete |
| add the jobs | one `JobRecord` for each job | stores the [job records](glossary.md#job-record) |
| change the state of jobs | one `JobUpdate` for each job | writes the state, the two times and the [error text](glossary.md#error-text) in each job record that is `submitted` or `running` |
| end an apply | the name of the dataset, the `ApplyResult`, the id of each job of the [apply input](glossary.md#apply-input) | stores the node records and the job line of each [applied job](glossary.md#applied-job), and writes `applied` or `refused` in the job record of each job of the apply input |
| write the counts | the id of the run, one `StepCounts` for each [step](glossary.md#step) | stores the counts in the run record |
| end the run | the id of the run, the [end state](glossary.md#end-state) | writes the end state and the time of the end |

The loop stores a delete before the [delete](glossary.md#delete) or the [clear](glossary.md#clear) starts. The loop adds the jobs
of a [plan](glossary.md#plan) before the loop starts them. The loop writes the counts after each plan and at
the end of the run. For the state of jobs, see [runner](runner.md).

Without "end a delete" as one operation, a node record can stay for a node that no
longer exists. Without "end an apply" as one operation, an [apply](glossary.md#apply) can read a [job
result](glossary.md#job-result) twice.

In "end an apply", a node record takes the place of the node record with the same [node
reference](glossary.md#node-reference). The write gives `applied` to each job that has a [job line](glossary.md#job-line) in the
[apply result](glossary.md#apply-result). The write gives `refused` to each other job of the [apply input](glossary.md#apply-input). A
job that the apply result does not name is one of them. So no job record stays `done`
after its apply.

A plan can hold a job that the run already started, because the plan reads no state of
the run. Before "add the jobs", the loop removes each job whose [hash](glossary.md#hash) a job record of
the run has. So a [failed job](glossary.md#failed-job) runs one time in a run.

### The records of a probe

The [server](glossary.md#server) gives each [scan request](glossary.md#scan-request) an id, as it gives one to a [run](glossary.md#run). For each [scan](glossary.md#scan) of
the scan request, the server creates one [job](glossary.md#job) and one [probe record](glossary.md#probe-record). See
[scan](scan.md).

```json
{
  "run": "5e0c7d1a-2b3f-4c8e-9a6d-7f1e2d3c4b5a",
  "job": "a4c1e8b2-6d7f-4e0a-8b9c-3d2e1f0a9b8c",
  "hash": "d6db314eb38272855f3910db234c58c11a7b912d7c345ff2532abb17d1c512e5",
  "dataset": "screen",
  "scan": {
    "id": "convert_init",
    "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
    "parameters": {"raw_path": "/raw/scan1", "plate_name": "plate"}
  },
  "state": "applied",
  "result": {"scan": "convert_init", "new": [], "changed": [], "same": 370,
             "not_seen": []},
  "started": "2026-12-01T10:12:00Z",
  "ended": "2026-12-01T10:13:00Z"
}
```

- `run` is the id of the scan request. The job and the [job mark](glossary.md#job-mark) of the [probe](glossary.md#probe) hold the
  same id.
- `scan` is a copy of the scan, as the [workflow](glossary.md#workflow) held it when the server accepted the
  scan request.
- `state`, `error` and the two times are the fields of a [job record](glossary.md#job-record). The
  server writes a [job update](glossary.md#job-update) of the [runner](glossary.md#runner) only in a probe record that is `submitted`
  or `running`.
- `result` is the [scan result](glossary.md#scan-result). The [apply](glossary.md#apply) computes it, and the server writes it with
  the [node records](glossary.md#node-record) of the [apply result](glossary.md#apply-result).

A scan has probed when the [job line](glossary.md#job-line) of its last probe holds the id, the [scan task](glossary.md#scan-task) with
the version and the [parameters](glossary.md#parameter) of the scan of the workflow. The server refuses a [run
request](glossary.md#run-request) while a scan of the workflow has not probed. The probe record is for a [user](glossary.md#user),
and the server decides nothing from it. So a [dataset](glossary.md#dataset) on another server needs no new
probe, see [sync](sync.md).

### One writer at a time

The [server](glossary.md#server) refuses a [run](glossary.md#run) for a [dataset](glossary.md#dataset) while a [run record](glossary.md#run-record) of the dataset is `active`.
The server also refuses a run and a [scan request](glossary.md#scan-request) while a [probe record](glossary.md#probe-record) of the
dataset is `submitted`, `running` or `done`. So two processes never write the
[lists](glossary.md#list) of one dataset.

A run has ended only when no [job record](glossary.md#job-record) of the run is `submitted` or `running`. A [job](glossary.md#job) can still
run after the [loop](glossary.md#loop) no longer exists. The server starts a new run only after that job
ends. The [runner](glossary.md#runner) always returns `done` or `failed` for such a job, also when its process no
longer exists. See [runner](runner.md).

The active run record and the [probe records](glossary.md#probe-record) are the only lock of a dataset, and they
are in one [database](glossary.md#database). So two servers must not work on one dataset at the same time. The
[framework](glossary.md#framework) does not check this rule.

### A run that stops

When the [server](glossary.md#server) starts again, no [loop](glossary.md#loop) holds the active [run](glossary.md#run). The server ends that run as
`stopped` when each of its [jobs](glossary.md#job) has ended. The [engine](glossary.md#engine) does not continue a run. The next
run creates only what is absent, and continues the work.

The next run follows two rules before its first [plan](glossary.md#plan).

1. **The stored delete.** The loop starts the [delete](glossary.md#delete) again with the stored [nodes](glossary.md#node), or the
   [clear](glossary.md#clear) for a [stored delete](glossary.md#stored-delete) with `system_task: "clear"`. The delete and the clear can run again
   on a node that they already changed, see [delete](delete.md) and
   [clear](clear.md).
2. **The job results with no apply.** The loop reads the [waiting job results](glossary.md#waiting-job-result) of the
   [dataset](glossary.md#dataset), and starts the [apply](glossary.md#apply) with the `to_apply` of each of these [job
   records](glossary.md#job-record), see [apply](apply.md).

A delete that started is finished. The next run removes each node of the stored delete,
also when the [user](glossary.md#user) changed the [workflow](glossary.md#workflow) after the delete started. A delete that stops
in the middle leaves folders that no [list](glossary.md#list) names, and [node records](glossary.md#node-record) for nodes that no
longer exist. Only the end of the same delete removes both. With the first rule, the
disk and the [records](glossary.md#record) stay in agreement.

The second rule only saves work. Without the [job records](glossary.md#job-record), for example on another
server, the nodes of these jobs are on disk and no list names them. The engine creates
the jobs again.

## Examples

A test checks the example of the [probe record](glossary.md#probe-record) against the `ProbeRecord` model.

```
uv run pytest tests/test_documents.py
```
