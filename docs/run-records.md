# The records of a run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`db.py`](../src/fractal_spec/models/run/db.py) | the server only | `RunRecord` | [`run-record`](../schemas/run-record.schema.json) |
| | | `JobRecord` | [`job-record`](../schemas/job-record.schema.json) |
| | | `StoredDelete` | [`stored-delete`](../schemas/stored-delete.schema.json) |

This page is a part of the [run](run.md) chapter. The counts of a step, `StepCounts`,
are a shape of that chapter.

## Purpose

A run can stop in the middle: the server fails, or a user stops the run. The next run
must lose no job that ended, and must leave no delete half done.

The engine holds no state of its own. So the loop of the engine can run in the server,
in another place, or in a test.

This page defines the three records of a run that the server stores in the database,
and what the loop reads and writes. The implementer of the server and the implementer
of the loop of the engine implement this page.

## Mechanism

### The three records

- **The run record.** The run record has the id of the run, the name of the dataset,
  the run request and a copy of the workflow. The run record also has the state of the
  run, and the counts of each step that the run reached. The copy of the workflow says
  which parameters the run had, also after the user changes the workflow. The state is
  `active` while the run has not ended. Then the state is the end state: `complete`,
  `incomplete` or `stopped`.
- **The job record.** The job record has the id of the run, the id of the job, the
  step, the primary node, and the state of the job. The state is `submitted`,
  `running`, `done` or `failed`. A failed job has its error text. The job record also
  states if an apply read the job result of the job.
- **The stored delete.** The stored delete has the name of the dataset and the nodes to
  delete. The stored delete of a run has the id of the run. A delete that a user
  starts has none, see [delete](delete.md). The nodes to bury are a stored delete with
  `bury: true`, see [bury](bury.md).

A run record and a job record each have two times: the start and the end. The times are
for a user. The engine compares no time, because the framework compares only the four
identifiers of a provenance (principle 9).

The engine creates a job from the node records and their provenance only, see
[run](run.md). A job record states what a job does now, for a user, and names the job
results that wait for an apply.

### What the loop reads

The loop reads six kinds of data:

- the workflow,
- the task definitions,
- the dataset record,
- the node records,
- the stored delete,
- the job records that are `done` with no apply.

### What the loop writes

Each write is one whole operation of the database, because the engine opens no
transaction. The loop has eight writes.

1. **Start a run.** The server creates the run record, with the state `active` and the
   time of the start.
2. **Store a delete.** The loop writes the stored delete before the delete starts.
3. **End a delete.** One write removes the node record of each removed node, writes each
   kept mark that the delete found, and removes the stored delete.
4. **Add the jobs.** The loop writes one job record for each job of a plan.
5. **Change the state of a job.** The loop writes each job update of the runner: the
   state and the time. A failed job gets its error text. See [runner](runner.md).
6. **End an apply.** One write adds the new node records and marks each job record that
   the apply read.
7. **Write the counts of a step.**
8. **End the run.** The loop writes the end state and the time of the end.

Without the third write as one operation, a node record can stay for a node that no
longer exists. Without the sixth, an apply can read a job result twice.

### One run at a time

The server refuses a run for a dataset while a run record of the dataset is `active`.
So two loops never write the lists of one dataset.

A run has ended only when each of its job records is `done` or `failed`. A job can still
run after the loop no longer exists. The server starts a new run only after that job
ends. The runner always returns an end state for such a job, also when its process no
longer exists. See [runner](runner.md).

The active run record is the only lock of a dataset, and it is in one database. So two
servers must not work on one dataset at the same time. The framework does not check
this rule.

### A run that stops

When the server starts again, no loop holds the active run. The server ends that run as
`stopped` when each of its jobs has ended. The engine does not continue a run. The next
run creates only what is absent, and continues the work.

The next run follows two rules before its first plan.

1. **The stored delete.** The loop starts the delete again with the stored nodes, or the
   bury for the stored nodes of a bury. The delete can run again on a node that no
   longer exists, see [delete](delete.md). When this delete finds a new kept mark, the
   delete removes no other node. The delete result names the nodes that already no
   longer exist, and the server removes their node records.
2. **The job results with no apply.** The loop starts the apply with the id of the run
   that stopped and the ids of these jobs, see [apply](apply.md).

A delete that started is finished. The next run removes each node of the stored delete,
also when the user changed the workflow after the delete started. A delete that stops
in the middle
leaves folders that no list names, and node records for nodes that no longer exist.
Only the end of the same delete removes both. With the first rule, the disk and the
records stay in agreement.

The second rule only saves work. Without the job records, for example on another
server, the nodes of these jobs are on disk and no list names them. The engine creates
the jobs again, and each task replaces the data.

## Witness

[`mock/witnesses/run_records_05.py`](../mock/witnesses/run_records_05.py) and
[`mock/witnesses/run_records_1x.py`](../mock/witnesses/run_records_1x.py), one script for
each OME-Zarr version. The loop of the mock stores the records in memory, and writes
the times of each run and of each job.

```
uv run python -m mock.witnesses.run_records_05
uv run python -m mock.witnesses.run_records_1x
```
