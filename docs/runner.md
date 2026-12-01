# Runner

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`db.py`](../src/fractal_spec/models/run/db.py) | the server only | `JobUpdate` | [`job-update`](../schemas/job-update.schema.json) |

The job, `Job`, is a shape of the [task](task.md) chapter. The job record, `JobRecord`,
is a shape of the [records of a run](run-records.md).

## Purpose

The server and the engine open no file of the dataset (principle 6). A job and a system
task run where the dataset is: on the machine of the user, or on a cluster. The runner
starts each process there, and tells the loop what happens to it.

This chapter defines the runner, the place, the job update, the cancel, and what
happens to a job whose process is gone.

## Mechanism

### One runner for each place

A place is where a process can open the folder of a dataset, for example one machine or
a Slurm cluster. A runner is for one place. A dataset is at one place, and the server
uses the runner of that place.

A runner knows no workflow, no step and no record. The loop holds the logic that is the
same at every place: the order of a run, what a failed job means, and each write in the
database. So a runner for a new place is small.

The runner does three things for the loop: it starts a process, it gives the state of a
job, and it cancels a job.

### Start a job

The loop gives the jobs of a plan to the runner. For each job, the runner starts one
process of the harness and gives the job to it, as a JSON document. The process runs in
the environment of the task package of the job, so that the harness finds the command
of the task. The runner keeps the environment of each task package at each version, see
[task package](task-package.md).

The runner decides when each process starts, and how many processes run at the same
time. The jobs of one plan do not depend on each other.

The runner starts a job one time. The runner does not start a failed job again (T9). A
later run makes the job again, see [run](run.md).

### The job update

The runner gives a job update when the state of a job changes. A job update has the id
of the job, the new state, the time of the change and, for a failed job, the error
text. The loop writes each job update in the job record.

| state | when |
| --- | --- |
| `submitted` | the runner has the job, and the process did not start |
| `running` | the process started |
| `done` | the harness ended with no error, and the job result is on disk |
| `failed` | the process ended in another way |

```json
{
  "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
  "state": "failed",
  "time": "2026-12-01T10:15:00Z",
  "error": "ValueError: the image has no channel DAPI"
}
```

A failed job has no job result, so the error text comes from the process. A harness
that ends with an error prints the error text last on its error output, see
[task](task.md). The runner gives the last lines of the error output of the process.
When the place ends the process, for example for memory or for time, the runner gives
the reason of the place.

The specification does not define where the runner keeps the full output of a process.

### Start a system task

The runner also starts each system task: the apply, the delete, the bury, the sync and
the keep.
A system task is one process at the place. The runner gives the input of the system
task to the process and gives the result back, as JSON documents.

A system task has no job record. When a system task fails, Fractal itself failed, and
the run stops, see [run](run.md).

### The cancel

A person can stop a run. The server tells the loop, and the loop does three things.

1. The loop starts no new plan and no new job.
2. The loop asks the runner to cancel each job of the run that is not over. The runner
   ends the process and gives a job update with the state `failed` and the error text
   `cancelled`.
3. The loop ends the run as `stopped`.

The loop does not cancel a system task. A delete, a bury or an apply that started runs
to its end, so that the lists and the records agree. A job that ended before the cancel has
its job result on disk. The next run starts the apply for that job, see
[records of a run](run-records.md).

### A job whose process is gone

The loop can end while jobs still run, for example when the server fails. A process on
a cluster does not need the server.

A runner must give the state of each job that it started, also after the server starts
again. So the runner keeps what it needs to find a process in a place that outlives the
server.

When the server starts again, it asks the runner for the state of each job record that
is `submitted` or `running`. The runner answers with a job update. When the runner
cannot find the process and the job has no job result, the state is `failed` and the
error text is `the process is gone`. So no job record stays `running` with no process.

When every job of the run is over, the server ends the run as `stopped`. A person who
does not want to wait can stop the run. Then the server cancels these jobs.

## Witness

The example of the job update is the witness. A test checks it against the `JobUpdate`
model. The loop of the mock takes the part of a local runner. It runs each job in a
process of its own, one after the other. It writes the state and the times of each job
in its job record.

```
uv run pytest tests/test_documents.py
uv run python -m mock.witnesses.run_records_05
uv run python -m mock.witnesses.run_records_1x
```
