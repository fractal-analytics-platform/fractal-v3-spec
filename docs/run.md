# Run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/run/common.py) | every version | `Plan`, `JobNotMade`, `StepState` | [`plan`](../schemas/plan.schema.json) |
| | | `Preview` | [`preview`](../schemas/preview.schema.json) |
| | | `StepCounts` | [`step-counts`](../schemas/step-counts.schema.json) |

The shapes are the same for every OME-Zarr version. The [run](glossary.md#run) uses the
[workflow](workflow.md), the [selection](selection.md), the [job](glossary.md#job) of the [task](task.md)
[chapter](glossary.md#chapter), the [apply](apply.md), the [delete](delete.md) and the [clear](clear.md).

## Purpose

A [user](glossary.md#user) submits a [workflow](glossary.md#workflow) for a [dataset](glossary.md#dataset). A [step](glossary.md#step) can have thousands of [jobs](glossary.md#job), so a [failed
job](glossary.md#failed-job) is the rule and not the exception. A later [run](glossary.md#run) must create only what is absent. At
the end of a run, the dataset must hold no [node](glossary.md#node) that the workflow does not require
(principle 3).

This [chapter](glossary.md#chapter) defines the [plan](glossary.md#plan), the [loop](glossary.md#loop), the [closed step](glossary.md#closed-step), the [current node](glossary.md#current-node), the
[preview](glossary.md#preview) and the end of a run. The [records of a run](run-records.md) are what the loop
reads and writes in the [database](glossary.md#database). The implementer of the [engine](glossary.md#engine) implements this
chapter. This chapter does not define how the engine finds the jobs that are [ready](glossary.md#ready-job).

## Mechanism

### The plan and the loop

The [engine](glossary.md#engine) has two parts: the [plan](glossary.md#plan) and the [loop](glossary.md#loop).

The plan is a function on [documents](glossary.md#document). The plan takes seven kinds of data:

- the [workflow](glossary.md#workflow),
- the [task definitions](glossary.md#task-definition),
- the [dataset record](glossary.md#dataset-record),
- the [node records](glossary.md#node-record),
- the [hash](glossary.md#hash) of each [applied job](glossary.md#applied-job),
- the [list](glossary.md#list-of-a-scan) of each [scan](glossary.md#scan),
- the id of the run.

The plan returns the [nodes](glossary.md#node) to delete, the nodes to clear and the [jobs](glossary.md#job) to run, for every
[step](glossary.md#step) of the workflow. The plan opens no file and reads no state of a [run](glossary.md#run). Each job of a plan holds the
id of the run, and a new id of its own that the plan creates. Before a run, the [server](glossary.md#server)
shows the preview. The plan reads only records, so it is the same in 0.5 and in [1.x](glossary.md#1x).

The loop orders a run. The loop requests a plan, starts the [delete](glossary.md#delete), the [clear](glossary.md#clear), the
jobs and the [apply](glossary.md#apply), and then requests the next plan with the new [records](glossary.md#record).

```mermaid
flowchart TD
    P["Plan<br/>the engine"] -- "a delete or a clear, no job runs, and no job result waits" --> D["Delete or Clear<br/>a system task"]
    D -- "the new records" --> P
    P -- "no delete and no clear" --> J["Jobs<br/>the runner, the harness, the task"]
    P -- "a delete or a clear, and a job runs or a job result waits" --> A
    J -- "a job result waits" --> A["Apply<br/>a system task"]
    A -- "the new records" --> P
    P -- "nothing to start, no job runs, and no job result waits" --> E["the end of the run"]
```

The diagram shows the order of the actions. The loop also requests a plan and starts new
jobs while other jobs still run, see "The loop".

### When the engine creates a job

For a [step](glossary.md#step), the [selections](glossary.md#selection) select the [nodes](glossary.md#node) of each [job](glossary.md#job), and the step gives the
[parameters](glossary.md#parameter). Each job has a [hash](glossary.md#hash): the hash of the [task](glossary.md#task) with its version, the values of
the parameters and the hash of each node. See [node](node.md).

An [applied job](glossary.md#applied-job) is a job whose [job result](glossary.md#job-result) the [apply](glossary.md#apply) accepted. The [engine](glossary.md#engine) creates no job
while an applied job with the same hash exists and each node of that job exists. The
engine compares the hash and nothing else (principle 9).

One applied job runs again: the job of a node with no data, when a job that is not
applied takes the node. See [clear](clear.md).

A job of a task with no [exact output](glossary.md#exact-output) can create no node. That job is applied too, and
its [job line](glossary.md#job-line) in the [ledger](ledger.md) is the only record of it.

So a later [run](glossary.md#run) of the same [workflow](glossary.md#workflow) creates only the jobs that are not applied. A
[failed job](glossary.md#failed-job) is not applied, and the later run creates it again. A [user](glossary.md#user) can delete a node
outside a run, see [delete](delete.md). Then the later run creates the job of the node
again.

A [candidate](glossary.md#candidate) of a step is a node that the primary selection of the step selects. For
each candidate, the [plan](glossary.md#plan) holds a job, or the candidate has one of four reasons for no
job:

- **Exists.** An applied job with the same hash exists.
- **Waiting.** An answer of a selection of the job is not final, or a node of the job
  has no data. See "A job that waits" and [clear](clear.md).
- **Blocked.** A required [node argument](glossary.md#node-argument) gets no node. See [selection](selection.md).
- **Refused.** The engine refuses the job. See [selection](selection.md). The engine
  also refuses the job when a job of an earlier step has the same hash.

The plan names each [blocked candidate](glossary.md#blocked-candidate) and each [refused candidate](glossary.md#refused-candidate), with its step and
the reason.

### The loop

The [loop](glossary.md#loop) requests a [plan](glossary.md#plan) at the start of the [run](glossary.md#run). The [engine](glossary.md#engine) returns the plan from
the [records](glossary.md#record) as they are now. The loop requests the next plan when the records change:
after each [apply](glossary.md#apply), each [delete](glossary.md#delete) and each [clear](glossary.md#clear).

A plan can hold three kinds of work, and the loop starts them in this order. The loop
starts the jobs from the plan that follows the delete and the clear.

1. **Delete.** The [delete](delete.md) removes the [nodes](glossary.md#node) of `deletes`. The [server](glossary.md#server)
   removes their [node records](glossary.md#node-record), and the [job line](glossary.md#job-line) of each [job](glossary.md#job) that is no longer applied.
2. **Clear.** The [clear](clear.md) removes the data of the nodes of `clears`. These
   are nodes of a [temporary step](glossary.md#temporary-step) that no later job needs.
3. **Jobs.** The [harness](glossary.md#harness) runs each job of the plan whose [hash](glossary.md#hash) no [job record](glossary.md#job-record) of the
   run has.

The loop starts the [apply](apply.md) on each [waiting job result](glossary.md#waiting-job-result), for the jobs of
every plan together. Only one apply runs at a time. The server stores the new node
records and the job lines of the [applied jobs](glossary.md#applied-job).

The delete, the clear and the apply are [system tasks](glossary.md#system-task). A table of [server](server.md)
states for each system task when it can start and what the loop stores for it.

A plan holds the jobs of every [step](glossary.md#step) that are [ready](glossary.md#ready-job). A job is ready when each of its
nodes exists and has its data, and each answer of its [selections](glossary.md#selection) is final. So one plan can hold a job of
`segment` for one image and a job of `measure` for another image.

```json
{
  "deletes": [{"path": "plate/A1/9_nuclei.zarr"}],
  "clears": [],
  "jobs": [
    {
      "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
      "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
      "hash": "4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448",
      "step": "segment",
      "ome_zarr_version": "1.0",
      "dataset_folder": "/data/screen",
      "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
      "command": "segment",
      "exact": ["label"],
      "primary": {
        "name": "image",
        "node": {
          "path": "plate/A1/0.zarr",
          "hash": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
        }
      },
      "secondary": {
        "container": {
          "path": "plate/A1",
          "hash": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"
        }
      },
      "parameters": {"label_name": "nuclei", "threshold": 0.5}
    }
  ],
  "blocked": [],
  "refused": [],
  "steps": [
    {"step": "convert", "jobs": 0, "exist": 384, "waiting": 0, "blocked": 0,
     "refused": 0, "closed": true},
    {"step": "segment", "jobs": 1, "exist": 383, "waiting": 0, "blocked": 0,
     "refused": 0, "closed": false},
    {"step": "measure", "jobs": 0, "exist": 383, "waiting": 1, "blocked": 0,
     "refused": 0, "closed": false},
    {"step": "well_table", "jobs": 0, "exist": 95, "waiting": 1, "blocked": 0,
     "refused": 0, "closed": false}
  ]
}
```

The jobs of one plan do not depend on each other, because every node of a job exists
before the plan. So the jobs of one plan can run at the same time.

The loop can start an apply while other jobs of the run still run, and can start the
jobs of the next plan next to them. Each node of a job exists before its plan, so a job
of the next plan does not depend on a job that still runs. The loop decides when it
starts an apply. A loop that waits for every job of a plan is also correct.

A delete or a clear starts only when no job runs, no apply runs and no job result waits
for its apply. A job that runs reads its nodes, and the apply writes the same [lists](glossary.md#list) as
the delete. The records do not hold the nodes of a waiting job result, so the plan
cannot name them.

A plan can hold a delete or a clear while a job runs or a job result waits. Then the
loop starts nothing from that plan. The loop waits for each job that runs, starts the
apply on each job result, and requests a new plan.

The plan reads no state of the run, so a job that the run started can be in the next
plan again. That job still runs, failed, waits for its apply, or has a changeset that
the apply refused. The loop starts a job with one hash only one time in a run. When a
plan holds nothing that the loop can start and a job still runs, the loop requests the
state of the jobs from the [runner](glossary.md#runner). The loop requests the state again until a job has
ended, see [runner](runner.md).

The run ends when three conditions hold.

- No job runs.
- No job result waits for its apply.
- The plan from the records as they are now holds no delete, no clear and no job that
  the loop can start.

A [cancel](glossary.md#cancel) or a failure of the [framework](glossary.md#framework) ends a run before the three conditions hold,
see "The end of a run".

### A job that waits

A [selection](glossary.md#selection) gives one of three answers for a [node](glossary.md#node): yes, no, or not final. A [job](glossary.md#job) that
is not applied can still create a node or set a free value, and that can change an
answer. See [selection](selection.md).

The [engine](glossary.md#engine) creates a job only when every answer of its selections is final. Without
this rule, a job runs on inputs that change later in the same [run](glossary.md#run). So a run deletes no
node that the same run created.

For example, `well_table` takes a well and the list of the tables of `measure` in the
well. The job of a well waits until each job that can add a table to the list is
applied, or has a final reason for no job.

The engine decides which jobs a job waits for. No field of a [task](glossary.md#task) or of a [step](glossary.md#step) says it.
An engine can wait for more jobs than the answer needs. The [plan](glossary.md#plan) states the number of
[waiting candidates](glossary.md#waiting-candidate) of each step, and names none of them.

### The closed step

A [step](glossary.md#step) is [closed](glossary.md#closed-step) when two conditions hold:

- each step that a [selection](glossary.md#selection) of the step names is closed,
- each [candidate](glossary.md#candidate) of the step has an [applied job](glossary.md#applied-job), or is a [blocked candidate](glossary.md#blocked-candidate) or a [refused
  candidate](glossary.md#refused-candidate) with a [final answer](glossary.md#final-answer).

A closed step gets no new [job](glossary.md#job) and no new [node](glossary.md#node) in the [run](glossary.md#run). A [scan](glossary.md#scan) is always closed,
because a run starts no [probe](glossary.md#probe). When each step that the selections of a job name is
closed, every answer of the job is final.

A [failed job](glossary.md#failed-job) is not applied, so its step stays open. Each job that waits for the failed
job waits until the end of the run.

### The current node

A [node](glossary.md#node) of a [job](glossary.md#job) is [current](glossary.md#current-node) when the [workflow](glossary.md#workflow) requires a job with the [hash](glossary.md#hash) of that job.
A node of a [scan](glossary.md#scan) is current when the workflow holds the scan. A node of a job is no
longer current in four cases:

- the [user](glossary.md#user) changes a [parameter](glossary.md#parameter) or the version of the [task](glossary.md#task),
- the primary [selection](glossary.md#selection) no longer selects the primary node of the job,
- a selection selects other nodes, for example one more table in a list,
- the workflow no longer has the [step](glossary.md#step).

A user loses each node that is not current. A [run](glossary.md#run) deletes the node when the answer is
final.

Then the [engine](glossary.md#engine) follows the [records](glossary.md#record). The engine deletes three more kinds of node, until
it finds no more:

- each node that a job created from a deleted node,
- each node inside a deleted node,
- each other node of the job of a deleted node, because the job writes every one of
  its nodes when it runs again.

The third rule is for a node of a job, and not for a node of a scan.

A user also loses the old node when the new node does not come. The run deletes the old
node before the job of the new node runs, because the new node can have the same path.
That job can fail, or the engine can refuse it. The run keeps no node that the workflow
does not require.

For example, the user changes a parameter of `segment`. The run deletes the 384 labels,
the 384 tables that `measure` created from them, and the 96 tables that `well_table`
created from these.

### The preview

A [user](glossary.md#user) must know what a [run](glossary.md#run) deletes before the run starts. The [preview](glossary.md#preview) is what the
[engine](glossary.md#engine) returns for a [workflow](glossary.md#workflow) and a [dataset](glossary.md#dataset), from the [records](glossary.md#record) as they are now. The
preview needs no run and changes nothing.

```json
{
  "steps": [
    {"step": "convert", "jobs": 384, "exist": 0, "waiting": 0, "blocked": 0,
     "refused": 0, "closed": false},
    {"step": "segment", "jobs": 0, "exist": 0, "waiting": 384, "blocked": 0,
     "refused": 0, "closed": false},
    {"step": "measure", "jobs": 0, "exist": 0, "waiting": 384, "blocked": 0,
     "refused": 0, "closed": false}
  ],
  "blocked": [],
  "refused": [],
  "deleted": [{"path": "import.zarr"}, {"path": "import.zarr/0"}],
  "overwrite": [{"path": "plate/A1/0.zarr"}, {"path": "plate/A1/0_nuclei.zarr"}],
  "maybe_overwrite": [],
  "not_seen": [{"path": "plate/H12/1.zarr"}],
  "foreign": []
}
```

In this example, the user changed a [parameter](glossary.md#parameter) of `convert` and removed the [scan](glossary.md#scan) of an
[import](glossary.md#import).

The preview holds the state of each [step](glossary.md#step), as the first [plan](glossary.md#plan) of a run states it (U1).
The preview also names each blocked candidate and each refused candidate, with the
reason, as that plan does.
A later step can have more [jobs](glossary.md#job) in the run than the preview states. When `jobs`,
`exist` and `waiting` of a step are zero and `blocked` is not zero, the step has a
wrong [selection](glossary.md#selection). The run creates no [node](glossary.md#node) for that step.

The preview names the nodes that a run deletes, in five groups. A node is in one group
only.

- **Deleted.** No job creates the node again. For example, the workflow no longer has
  the step or the scan of the node.
- **Overwrite.** The job of the node runs again: the workflow requires a job of the same
  step on the same primary node.
- **Maybe overwrite.** An answer of a selection of the job of the node is not final. A
  run can delete the node.
- **Not seen.** The job of the node runs again, and the node comes from a node of a
  scan that the last [probe](glossary.md#probe) did not return. The job can fail, for example when the raw
  files are in an archive. See [scan](scan.md).
- **Foreign.** The node is a [foreign node](glossary.md#foreign-node), and its path is inside the folder of a node
  that the run deletes. The run removes its data, and no job creates that data again.
  See [delete](delete.md).

A node that a job created from a node of a group is in the same group. When the nodes of
that job are in more than one group, the node is in the first of these groups: deleted,
not seen, overwrite, maybe overwrite. "The job runs again" does not promise a new node,
because the job can fail.

The preview does not bind a run. A run plans from the records as they are when the run
starts.

### What does not stop a run

A [failed job](glossary.md#failed-job) does not stop the other [jobs](glossary.md#job) of the [run](glossary.md#run). The [apply](glossary.md#apply) runs on the [job results](glossary.md#job-result)
that exist, and the next [plan](glossary.md#plan) holds each job that is [ready](glossary.md#ready-job).

For example, `segment` fails on 2 of the 384 images, and both images are in the well
`B3`. The 2 jobs of `measure` for these images wait, and so does the job of
`well_table` for the well `B3`. The other 95 wells get their table.

| step | done | failed | waiting | closed |
| --- | --- | --- | --- | --- |
| `segment` | 382 | 2 | 0 | no |
| `measure` | 382 | 0 | 2 | no |
| `well_table` | 95 | 0 | 1 | no |

Only a failure of the [framework](glossary.md#framework) stops a run: a [system task](glossary.md#system-task) fails or cannot
start, or the loop cannot reach the runner. A job that cannot start is a failed job. A
run has no limit for the number of failed jobs.

### The end of a run

A [run](glossary.md#run) is incomplete only when a second run of the same [workflow](glossary.md#workflow) can change the [dataset](glossary.md#dataset).
A run ends in one of three states.

- **Complete.** Every [step](glossary.md#step) is [closed](glossary.md#closed-step) in the last [plan](glossary.md#plan) of the run.
- **Incomplete.** At least one step is not closed in the last plan: a [job](glossary.md#job) failed, or
  the [apply](glossary.md#apply) refused a [changeset](glossary.md#changeset) of a job.
- **Stopped.** The [framework](glossary.md#framework) failed, or a [user](glossary.md#user) stopped the run. See
  [runner](runner.md) for the [cancel](glossary.md#cancel).

A [blocked candidate](glossary.md#blocked-candidate) and a [refused candidate](glossary.md#refused-candidate) do not make a run incomplete. A second run
gives the same answer for them, and changes nothing. After a complete run, a second run
of the same workflow starts no job and deletes no [node](glossary.md#node).

A run reports the number of nodes that the [delete](glossary.md#delete) removed. A run also reports the
counts of each step:

- the jobs of the run that ended with a [job result](glossary.md#job-result),
- the [failed jobs](glossary.md#failed-job) of the run,
- the changesets that the apply refused,
- the state of the step in the last plan: the [applied jobs](glossary.md#applied-job), the [waiting candidates](glossary.md#waiting-candidate), the
  blocked candidates, the refused candidates, and if the step is closed.

The [engine](glossary.md#engine) reports facts. A blocked candidate names its step and its primary node, and
its text names the [node argument](glossary.md#node-argument) that got no node. The engine does not say if a failed job or a mistake in the
workflow is the cause.

## Examples

[`mock/examples/rounds.py`](../mock/examples/rounds.py), one script for every
OME-Zarr version. The script holds only records. It takes the part of the [loop](glossary.md#loop), of the
[harness](glossary.md#harness) and of the [apply](glossary.md#apply), and opens no file. Its loop waits for every job of a
plan before the apply. It does four [runs](glossary.md#run): a run with a [failed job](glossary.md#failed-job),
the run that continues the work, a run that changes nothing, and a run after a new
[parameter](glossary.md#parameter).

The [plan](glossary.md#plan) of the mock waits for more [jobs](glossary.md#job) than an answer needs: a job that takes a list
waits until each [step](glossary.md#step) that its [selection](glossary.md#selection) names is [closed](glossary.md#closed-step).

```
uv run python -m mock.examples.rounds
```

The [examples](glossary.md#examples) of the plan and of the [preview](glossary.md#preview) are checked against the `Plan` model and
the `Preview` model.

```
uv run pytest tests/test_documents.py
```
