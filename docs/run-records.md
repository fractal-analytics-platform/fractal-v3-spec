# The records of a run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`db.py`](../src/fractal_spec/models/run/db.py) | the server only | `RunRecord` | [`run-record`](../schemas/run-record.schema.json) |
| | | `JobRecord` | [`job-record`](../schemas/job-record.schema.json) |
| | | `ProbeRecord` | [`probe-record`](../schemas/probe-record.schema.json) |
| | | `StoredDelete` | [`stored-delete`](../schemas/stored-delete.schema.json) |

This page is a part of the [run](run.md) chapter. The counts of a step, `StepCounts`,
are a shape of that chapter. The job line, `JobLine`, is a shape of the
[ledger](ledger.md) chapter.

## Purpose

A run can stop in the middle: the server fails, or a user stops the run. The next run
must lose no job that ended, and must leave no delete half done.

The engine holds no state of its own. So the loop of the engine can run in the server,
in another place, or in a test.

This page defines the records that the server stores in the database for a run and for
a probe, and what the loop reads and writes. The implementer of the server and the
implementer of the loop of the engine implement this page.

## Mechanism

### The records

- **The run record.** The run record has the id of the run, the name of the dataset,
  the run request and a copy of the workflow. The run record also has the state of the
  run, the number of nodes that the delete removed, and the counts of each step. The
  copy of the workflow says which parameters the run had, also after the user changes
  the workflow. The state is `active` while the run has not ended. Then the state is
  the end state: `complete`, `incomplete` or `stopped`.
- **The job record.** The job record has the id of the run, the id of the job, the hash
  of the job, the step, the primary node, and the state of the job. The state is
  `submitted`, `running`, `done` or `failed`. A failed job has its error text. The job
  record also states if an apply read the job result of the job.
- **The probe record.** The probe record is the record of one probe. See "The records
  of a probe".
- **The stored delete.** The stored delete has the name of the dataset and the nodes to
  delete. The stored delete of a run has the id of the run. A delete that a user
  starts has none, see [delete](delete.md). The nodes of a clear are a stored delete
  with `clear: true`, see [clear](clear.md).

The server also stores the job line of each applied job, as the ledger holds it. The
job line holds the hash of the job and the hash of each node that the job created. A
job that created no node has only this record. The server stores the job line of each
probe in the same way. The job lines of a scan give its list and its last probe.

A run record and a job record each have two times: the start and the end. The times are
for a user. The engine compares no time, because the framework compares only hashes
(principle 9).

The engine creates a job from the node records and the applied jobs only, see
[run](run.md). A job record states what a job does now, for a user. The job records
also name the jobs that the run started, and the job results that wait for an apply.

### What the loop reads

The loop reads eight kinds of data:

- the workflow,
- the task definitions,
- the dataset record,
- the node records,
- the hash of each applied job whose nodes all exist,
- the list of each scan, from the job lines of its probes,
- the stored delete,
- the job records of the run.

### What the loop writes

Each write is one whole operation of the database, because the engine opens no
transaction. The loop has nine writes.

1. **Start a run.** The server creates the run record, with the state `active` and the
   time of the start.
2. **Store a delete.** The loop writes the stored delete before the delete or the
   clear starts.
3. **End a delete.** One write removes the node record of each removed node and the job
   line of each job that is no longer applied, and removes the stored delete. The same
   write adds the number of removed nodes to the run record.
4. **End a clear.** One write sets the state `no_data` in the node record of each
   cleared node, and removes the stored delete.
5. **Add the jobs.** The loop writes one job record for each job of a plan that the
   loop starts.
6. **Change the state of a job.** The loop writes each job update of the runner: the
   state and the time. A failed job gets its error text. See [runner](runner.md).
7. **End an apply.** One write stores the node records and the job line of each applied
   job, and marks each job record that the apply read. A node record takes the place of
   the node record with the same node reference.
8. **Write the counts.** After each round, the loop writes the counts of every step.
9. **End the run.** The loop writes the end state and the time of the end.

Without the third write as one operation, a node record can stay for a node that no
longer exists. Without the seventh, an apply can read a job result twice.

A plan can hold a job that the run already started, because the plan reads no state of
the run. Before the fifth write, the loop removes each job whose hash a job record of
the run has. So a failed job runs one time in a run.

### The records of a probe

The server gives each scan request an id, as it gives one to a run. For each scan of
the scan request, the server creates one job and one probe record. See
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
    "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
  },
  "state": "done",
  "applied": true,
  "result": {"scan": "convert_init", "new": [], "changed": [], "same": 370,
             "not_seen": []},
  "started": "2026-12-01T10:12:00Z",
  "ended": "2026-12-01T10:13:00Z"
}
```

- `run` is the id of the scan request. The job and the job mark of the probe hold the
  same id.
- `scan` is a copy of the scan, as the workflow held it when the server accepted the
  scan request.
- `state`, `error`, `applied` and the two times are the fields of a job record. The
  server writes each job update of the runner in the probe record.
- `result` is the scan result. The apply computes it, and the server writes it with
  the node records of the apply result.

A scan has probed when the job line of its last probe holds the id, the scan task with
the version and the parameters of the scan of the workflow. The server refuses a run
request while a scan of the workflow has not probed. The probe record is for a user,
and the server decides nothing from it. So a dataset on another server needs no new
probe, see [sync](sync.md).

### One writer at a time

The server refuses a run for a dataset while a run record of the dataset is `active`.
The server also refuses a run and a scan request while a probe of the dataset has not
ended, or has a job result that waits for its apply. So two processes never write the
lists of one dataset.

A run has ended only when each of its job records is `done` or `failed`. A job can still
run after the loop no longer exists. The server starts a new run only after that job
ends. The runner always returns an end state for such a job, also when its process no
longer exists. See [runner](runner.md).

The active run record and the probe records are the only lock of a dataset, and they
are in one database. So two servers must not work on one dataset at the same time. The
framework does not check this rule.

### A run that stops

When the server starts again, no loop holds the active run. The server ends that run as
`stopped` when each of its jobs has ended. The engine does not continue a run. The next
run creates only what is absent, and continues the work.

The next run follows two rules before its first plan.

1. **The stored delete.** The loop starts the delete again with the stored nodes, or the
   clear for a stored delete with `clear: true`. The delete and the clear can run again
   on a node that they already changed, see [delete](delete.md) and
   [clear](clear.md).
2. **The job results with no apply.** The loop starts the apply with the id of the run
   that stopped and the ids of these jobs, see [apply](apply.md).

A delete that started is finished. The next run removes each node of the stored delete,
also when the user changed the workflow after the delete started. A delete that stops
in the middle leaves folders that no list names, and node records for nodes that no
longer exist. Only the end of the same delete removes both. With the first rule, the
disk and the records stay in agreement.

The second rule only saves work. Without the job records, for example on another
server, the nodes of these jobs are on disk and no list names them. The engine creates
the jobs again.

## Witness

The example of the probe record is the witness. A test checks it against the
`ProbeRecord` model.

```
uv run pytest tests/test_documents.py
```
