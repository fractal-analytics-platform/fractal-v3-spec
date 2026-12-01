# The records of a run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`db.py`](../src/fractal_spec/models/run/db.py) | the server only | `RunRecord` | [`run-record`](../schemas/run-record.schema.json) |
| | | `JobRecord` | [`job-record`](../schemas/job-record.schema.json) |
| | | `StoredDelete` | [`stored-delete`](../schemas/stored-delete.schema.json) |

This document is a part of the [run](run.md) chapter. The counts of a step, `StepCounts`,
are a shape of that chapter.

## Purpose

A run can stop in the middle: the server fails, or a person stops the run. The next run
must lose no job that ended, and must leave no delete half done.

The engine keeps no state of its own. So the loop of the engine can run in the server,
in another place, or in a test. This document defines the three records of a run that
the server keeps in the database, and what the loop reads and writes.

## Mechanism

### The three records

- **The run record.** It has the id of the run, the name of the dataset, the run
  request and a copy of the workflow. It also has the state of the run, and the counts
  of each step that the run reached. The copy says which parameters the run had, also
  after the user changes the workflow. The state is `active` while
  the run is not over. Then it is the end state: `complete`, `incomplete` or `stopped`.
- **The job record.** It has the id of the run, the id of the job, the step, the primary
  node, and the state of the job. The state is `submitted`, `running`, `done` or
  `failed`. A failed job has its error text. The job record also states if
  an apply read the job result of the job.
- **The times.** A run record and a job record each have two times: the start and the
  end. The times are for a person. The engine compares no time (principle 9).
- **The stored delete.** It has the name of the dataset and the list of the nodes to
  delete. The stored delete of a run has the id of the run. A delete that a person
  starts has none, see [delete](delete.md). The list of a bury is a stored delete with
  `bury: true`, see [bury](bury.md).

The engine decides nothing from a job record. The engine makes a job from the node
records and their provenance only, see [run](run.md). A job record states what a job
does now, for a person, and names the job results that wait for an apply.

### What the loop reads

The loop reads six things: the workflow, the task definitions, the dataset record, the
node records, the stored delete, and the job records that are `done` with no apply.

### What the loop writes

Each write is one whole operation of the database, because the engine opens no
transaction. The loop has eight writes.

1. **Start a run.** The server makes the run record, with the state `active` and the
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

Without the third write as one operation, a node record can stay for a node that is
gone. Without the sixth, an apply can read a job result twice.

### One run at a time

The server refuses a run for a dataset while a run record of the dataset is `active`.
So two loops never write the lists of one dataset.

A run is over only when each of its job records is `done` or `failed`. A job can still
run after the loop is gone. No new run starts before that job ends. The runner always
gives an end state for such a job, also when its process is gone. See
[runner](runner.md).

The active run record is the only lock of a dataset, and it is in one database. So two
servers must not work on one dataset at the same time. Fractal does not check this.

### A run that stops

When the server starts again, no loop holds the active run. The server ends that run as
`stopped` when each of its jobs is over. The engine does not continue a run. The next run makes only what is absent,
so the next run is the way to continue.

The next run does two things before its first plan.

1. **The stored delete.** The loop starts the delete again with the stored list, or the
   bury for a stored list of a bury. The
   delete can run again on a node that is gone, see [delete](delete.md). A delete that
   started is finished, also when the user changed the workflow after it. When this
   delete finds a new kept mark, it removes no more node. The delete result names the
   nodes that are gone already, and the server removes their node records.
2. **The job results with no apply.** The loop starts the apply with the id of the run
   that stopped and the ids of these jobs, see [apply](apply.md).

The first rule keeps the disk and the records in agreement. A delete that stops in the
middle leaves folders that no list names, and node records for nodes that are gone.
Only the end of the same delete removes both.

The second rule is a saving and not a condition. Without the job records, for example
on another server, the nodes of these jobs are on disk and no list names them. The
engine makes the jobs again, and each task replaces the data.

## Witness

[`mock/witnesses/run_records_05.py`](../mock/witnesses/run_records_05.py) and
[`mock/witnesses/run_records_1x.py`](../mock/witnesses/run_records_1x.py), one script for
each OME-Zarr version. The loop of the mock keeps the records in memory, and writes
the times of each run and of each job.

```
uv run python -m mock.witnesses.run_records_05
uv run python -m mock.witnesses.run_records_1x
```
