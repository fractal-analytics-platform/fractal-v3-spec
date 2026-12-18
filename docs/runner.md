# Runner

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`db.py`](../src/fractal_spec/models/run/db.py) | the server only | `JobUpdate` | [`job-update`](../schemas/job-update.schema.json) |

The [job](glossary.md#job), `Job`, is a shape of the [task](task.md) [chapter](glossary.md#chapter). The [job record](glossary.md#job-record), `JobRecord`,
is a shape of the [records of a run](run-records.md).

## Purpose

The [server](glossary.md#server) and the [engine](glossary.md#engine) open no file of the [dataset](glossary.md#dataset) (principle 6). A [job](glossary.md#job) and a [system
task](glossary.md#system-task) run where the dataset is: on the machine of the [user](glossary.md#user), or on a cluster. The [runner](glossary.md#runner)
starts each process there, and returns the state of each job to the [loop](glossary.md#loop).

This [chapter](glossary.md#chapter) defines the runner, the [place](glossary.md#place) and the four operations of the runner. This
chapter also defines the [job update](glossary.md#job-update), the [cancel](glossary.md#cancel), and what happens to a job whose
process no longer exists.
The implementer of a runner implements this chapter. This chapter does not define where
the runner stores the full output of a process.

## Mechanism

### One runner for each place

A [place](glossary.md#place) is where a process can open the folder of a [dataset](glossary.md#dataset), for example one machine or
a Slurm cluster. A [runner](glossary.md#runner) is for one place. A dataset is at one place, and the [server](glossary.md#server)
uses the runner of that place.

The [loop](glossary.md#loop) holds the logic that is the same at every place: the order of a [run](glossary.md#run), what a
[failed job](glossary.md#failed-job) means, and each write in the [database](glossary.md#database). A runner reads no [workflow](glossary.md#workflow), no [step](glossary.md#step)
and no [record](glossary.md#record). With this split, a runner for a new place is small.

The runner has four operations. The loop and the server use them.

| operation | takes | returns |
| --- | --- | --- |
| start jobs | a set of [jobs](glossary.md#job), each a `Job` | nothing |
| state of jobs | the ids of a set of jobs | one [job update](glossary.md#job-update) for each job, a `JobUpdate` |
| cancel jobs | the ids of a set of jobs | nothing |
| system task | the name of the [system task](glossary.md#system-task), the name of the dataset, and the input | the result |

Each operation takes [documents](glossary.md#document) and returns documents. How a program calls an operation
is for the implementation. The table states what the loop and the server use. A runner
can do more.

### Start jobs

The [loop](glossary.md#loop) passes the [jobs](glossary.md#job) that it starts from a [plan](glossary.md#plan) to the [runner](glossary.md#runner), as one set. For each job,
the runner starts one process of the [harness](glossary.md#harness) and passes the job to it, as a JSON
[document](glossary.md#document). The process runs in the [environment](glossary.md#environment) of the [task package](glossary.md#task-package) of the job, so that
the harness finds the [command](glossary.md#command) of the [task](glossary.md#task). The runner stores the environment of each
task package at each version, see [task package](task-package.md).

The [server](glossary.md#server) passes the jobs of the [probes](glossary.md#probe) of a [scan request](glossary.md#scan-request) to the runner in the
same way, see [scan](scan.md). For the job of a probe, the harness writes the [scan
input](glossary.md#scan-input). No loop takes part. The server requests the state of the job and writes each
[job update](glossary.md#job-update) in the [probe record](glossary.md#probe-record). The server starts the [apply](glossary.md#apply) when the job is
`done`.

The jobs that the loop passes to the runner do not depend on each other, see
[run](run.md). So the runner decides when each
process starts, and how many processes run at the same time. The runner gets the jobs
as a set, so it can start them together.

The runner starts a job one time. The runner does not start a [failed job](glossary.md#failed-job) again (T9). A
later [run](glossary.md#run) creates the job again, see [run](run.md).

### The job update

The [loop](glossary.md#loop) requests the state of each [job](glossary.md#job) of the [run](glossary.md#run) that has not ended. The [runner](glossary.md#runner)
returns one [job update](glossary.md#job-update) for each job. A job update has the id of the job, the state, the
time of the start and the time of the end. The job update of a [failed job](glossary.md#failed-job) also has the
[error text](glossary.md#error-text). When the loop requests the state is for the implementation.

| state | when | times |
| --- | --- | --- |
| `submitted` | the runner has the job, and the process did not start | none |
| `running` | the process started | `started` |
| `done` | the [harness](glossary.md#harness) ended with no error, and the [job result](glossary.md#job-result) exists | `started` and `ended` |
| `failed` | the process ended in another way, or did not start | `ended`, and `started` when the process started |

```json
{
  "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
  "state": "failed",
  "started": "2026-12-01T10:12:00Z",
  "ended": "2026-12-01T10:15:00Z",
  "error": "ValueError: the image has no channel DAPI"
}
```

A job update holds the state of the job at the time of the request. A job can start and
end between two requests. Then the loop gets `done` after `submitted`, with the two
times. `started` and `ended` are the times at the [place](glossary.md#place).

The loop writes a job update only in a [job record](glossary.md#job-record) that is `submitted` or `running`,
and only when the state differs. The loop writes the state, the two times and the error text. The
runner writes nothing in the [database](glossary.md#database).

The runner returns the same state at each request for a job that has ended. The [server](glossary.md#server) can fail
after a request and before the write, and then the server requests the state again.

With `done`, the [apply](glossary.md#apply) can find the job result from the id of the run and the id of the
job. Where the job result is until its apply is for the implementation, see
[changeset](changeset.md).

A failed job has no job result, so the error text comes from the process. A harness
that ends with an error prints the error text last on its error output, see
[task](task.md). The runner returns the last lines of the error output of the process.
When the place ends the process, for example for memory or for time, the runner returns
the reason of the place.

### Start a system task

The [runner](glossary.md#runner) also starts each [system task](glossary.md#system-task): the [apply](glossary.md#apply), the [delete](glossary.md#delete), the [clear](glossary.md#clear) and the
[sync](glossary.md#sync). A system task is one process at the [place](glossary.md#place). The operation takes the name of
the system task, the name of the [dataset](glossary.md#dataset) and the input. The runner passes the input to
the process and returns the result, as JSON [documents](glossary.md#document). The operation ends when the
process ends.

The runner does the same for each of the four system tasks. The [loop](glossary.md#loop) and the [server](glossary.md#server)
decide when a system task starts and what they store for it, see
[server](server.md).

For one dataset, the runner starts a system task only after each earlier system task of
that dataset has ended. A system task can continue at the place after the server fails.
The next [run](glossary.md#run) or the server then starts the same system task a second time. With this
rule, the second process starts after the first process has ended. So two system tasks
never write the [lists](glossary.md#list) and the [ledger](glossary.md#ledger) of a dataset at the same time.

The server loses the result of a system task that continues without the server. The
second system task returns it. The delete, the clear and the apply of the jobs of a run
return the same result when they run again.

A system task has no [job record](glossary.md#job-record). When a system task fails, the [framework](glossary.md#framework) failed, and
the run stops, see [run](run.md).

### The cancel

A [user](glossary.md#user) can stop a [run](glossary.md#run). The [server](glossary.md#server) tells the [loop](glossary.md#loop), and the loop does three steps.

1. The loop requests no new [plan](glossary.md#plan) and starts no new [job](glossary.md#job).
2. The loop tells the [runner](glossary.md#runner) to cancel each job of the run that has not ended, as one
   set. The runner ends each process. The [job update](glossary.md#job-update) of a job that the runner ended
   has the state `failed` and the [error text](glossary.md#error-text) `cancelled`.
3. The loop requests the state of these jobs until each job has ended. When each job of
   the run has ended and no system task runs, the loop ends the run as `stopped`.

The loop does not cancel a [system task](glossary.md#system-task). A [delete](glossary.md#delete), a [clear](glossary.md#clear) or an [apply](glossary.md#apply) that started runs
to its end, so that the [lists](glossary.md#list) and the [records](glossary.md#record) agree.

A job that ended before the [cancel](glossary.md#cancel) keeps its state. A job that is `done` has its [job
result](glossary.md#job-result), and the next run starts the apply for that job, see
[records of a run](run-records.md).

### A job whose process no longer exists

The [loop](glossary.md#loop) can end while [jobs](glossary.md#job) still run, for example when the [server](glossary.md#server) fails. A process on
a cluster continues without the server.

The loop and the server name a job to the [runner](glossary.md#runner) by the id of the job only. A runner
must return the state of each job that it started, also after the server starts again.
So the runner stores what it needs to find a process in a [place](glossary.md#place) that outlives the
server. The runner must be able to find the process from the time when the process
starts.

When the server starts again, the server requests from the runner the state of each [job
record](glossary.md#job-record) and each [probe record](glossary.md#probe-record) that is `submitted` or `running`. The runner answers with
a [job update](glossary.md#job-update). When the runner cannot find the process and the job has no [job result](glossary.md#job-result),
the state is `failed` and the [error text](glossary.md#error-text) is `the process is gone`. So no job record
stays `running` with no process. When the runner cannot find the process and the job
has a job result, the state is `done`.

When every job of the [run](glossary.md#run) has ended, the server ends the run as `stopped`. A [user](glossary.md#user) who
does not want to wait can stop the run. Then the server cancels the jobs that still
run.

## Examples

A test checks the example of the [job update](glossary.md#job-update) against the `JobUpdate` model.

```
uv run pytest tests/test_documents.py
```
