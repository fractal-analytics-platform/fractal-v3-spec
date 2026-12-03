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
happens to a job whose process no longer exists. The implementer of a runner implements
this chapter. This chapter does not define where the runner stores the full output of a
process.

## Mechanism

### One runner for each place

A place is where a process can open the folder of a dataset, for example one machine or
a Slurm cluster. A runner is for one place. A dataset is at one place, and the server
uses the runner of that place.

The loop holds the logic that is the same at every place: the order of a run, what a
failed job means, and each write in the database. A runner reads no workflow, no step
and no record. With this split, a runner for a new place is small.

The runner does three actions for the loop: it starts a process, it returns the state
of a job, and it cancels a job.

### Start a job

The loop passes the jobs of a plan to the runner. For each job, the runner starts one
process of the harness and passes the job to it, as a JSON document. The server passes
the job of a probe to the runner in the same way, see [scan](scan.md). The process runs in
the environment of the task package of the job, so that the harness finds the command
of the task. The runner stores the environment of each task package at each version, see
[task package](task-package.md).

For the job of a probe, the harness writes the scan input. No loop takes part: the
server writes each job update in the probe record, and starts the apply when the job is
`done`.

The jobs of one plan are independent of each other. So the runner decides when each
process starts, and how many processes run at the same time.

The runner starts a job one time. The runner does not start a failed job again (T9). A
later run creates the job again, see [run](run.md).

### The job update

The runner returns a job update when the state of a job changes. A job update has the id
of the job, the new state, the time of the change and, for a failed job, the error
text. The loop writes each job update in the job record.

| state | when |
| --- | --- |
| `submitted` | the runner has the job, and the process did not start |
| `running` | the process started |
| `done` | the harness ended with no error, and the job result exists |
| `failed` | the process ended in another way |

With `done`, the apply can find the job result from the id of the run and the id of the
job. Where the job result is until its apply is for the implementation, see
[changeset](changeset.md).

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
[task](task.md). The runner returns the last lines of the error output of the process.
When the place ends the process, for example for memory or for time, the runner returns
the reason of the place.

### Start a system task

The runner also starts each system task: the apply, the delete, the clear and the
sync. A system task is one process at the place. The runner passes the input of the
system task to the process and returns the result, as JSON documents.

A system task has no job record. When a system task fails, the framework failed, and
the run stops, see [run](run.md).

### The cancel

A user can stop a run. The server tells the loop, and the loop does three steps.

1. The loop requests no new plan and starts no new job.
2. The loop tells the runner to cancel each job of the run that has not ended. The
   runner ends the process and returns a job update with the state `failed` and the
   error text `cancelled`.
3. The loop ends the run as `stopped`.

The loop does not cancel a system task. A delete, a clear or an apply that started runs
to its end, so that the lists and the records agree.

A job that ended before the cancel has its job result. The next run starts the
apply for that job, see [records of a run](run-records.md).

### A job whose process no longer exists

The loop can end while jobs still run, for example when the server fails. A process on
a cluster continues without the server.

A runner must return the state of each job that it started, also after the server starts
again. So the runner stores what it needs to find a process in a place that outlives the
server.

When the server starts again, the server requests from the runner the state of each job
record and each probe record that is `submitted` or `running`. The runner answers with
a job update. When the runner cannot find the process and the job has no job result,
the state is `failed` and the error text is `the process is gone`. So no job record
stays `running` with no process.

When every job of the run has ended, the server ends the run as `stopped`. A user who
does not want to wait can stop the run. Then the server cancels the jobs that still
run.

## Witness

The example of the job update is the witness. A test checks it against the `JobUpdate`
model.

```
uv run pytest tests/test_documents.py
```
