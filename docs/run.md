# Run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/run/common.py) | every version | `Plan`, `JobNotMade`, `StepState` | [`plan`](../schemas/plan.schema.json) |
| | | `Preview` | [`preview`](../schemas/preview.schema.json) |
| | | `StepCounts` | [`step-counts`](../schemas/step-counts.schema.json) |

The shapes are the same for every OME-Zarr version. The run uses the
[workflow](workflow.md), the [selection](selection.md), the job of the [task](task.md)
chapter, the [apply](apply.md), the [delete](delete.md) and the [clear](clear.md).

## Purpose

A user submits a workflow for a dataset. A step can have thousands of jobs, so a failed
job is the rule and not the exception. A later run must create only what is absent. At
the end of a run, the dataset must hold no node that the workflow does not require
(principle 3).

This chapter defines the plan, the round, the closed step, the current node, the
preview and the end of a run. The [records of a run](run-records.md) are what the loop
reads and writes in the database. The implementer of the engine implements this
chapter. This chapter does not define how the engine finds the jobs that are ready.

## Mechanism

### The plan and the loop

The engine has two parts: the plan and the loop.

The plan is a function on documents. The plan takes six kinds of data:

- the workflow,
- the task definitions,
- the dataset record,
- the node records,
- the hash of each applied job,
- the list of each scan.

The plan returns the nodes to delete, the nodes to clear and the jobs to run, for every
step of the workflow. The plan opens no file and reads no state of a run. So the server can show a
plan with no run. The plan reads only records, so it is the same in 0.5 and in 1.x.

The loop orders a run. The loop requests a plan, starts the delete, the clear, the
jobs and the apply, and then requests the next plan with the new records.

### When the engine creates a job

For a step, the selections select the nodes of each job, and the step gives the
parameters. Each job has a hash: the hash of the task with its version, the values of
the parameters and the hash of each node. See [node](node.md).

An applied job is a job whose job result the apply accepted. The engine creates no job
while an applied job with the same hash exists and each node of that job exists. The
engine compares the hash and nothing else (principle 9).

A job of a task with no exact output can create no node. That job is applied too, and
its job line in the [ledger](ledger.md) is the only record of it.

So a later run of the same workflow creates only the jobs that are not applied. A
failed job is not applied, and the later run creates it again. A user can delete a node
outside a run, see [delete](delete.md). Then the later run creates the job of the node
again.

A candidate of a step is a node that the primary selection of the step selects. For
each candidate, the plan holds a job, or the candidate has one of four reasons for no
job:

- **Exists.** An applied job with the same hash exists.
- **Waiting.** An answer of a selection of the job is not final. See "A job that
  waits".
- **Blocked.** A required node argument gets no node. See [selection](selection.md).
- **Refused.** The engine refuses the job. See [selection](selection.md). The engine
  also refuses the job when a job of an earlier step has the same hash.

The plan names each blocked candidate and each refused candidate, with its step and
the reason.

### The round

A run is a sequence of rounds. A round has five actions.

1. **Plan.** The engine returns the plan, from the records as they are now.
2. **Delete.** The [delete](delete.md) removes the nodes of `deletes`. The server
   removes their node records, and the job line of each job that is no longer applied.
3. **Clear.** The [clear](clear.md) removes the data of the nodes of `clears`. These
   are nodes of a temporary step that no later job needs.
4. **Jobs.** The harness runs each job of the plan.
5. **Apply.** The [apply](apply.md) runs on the job results of these jobs. The server
   stores the new node records and the job lines of the applied jobs.

A plan holds the jobs of every step that are ready. A job is ready when each of its
nodes exists and each answer of its selections is final. So one plan can hold a job of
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
before the plan. So the jobs of one plan can run at the same time. The loop can request
the next plan after an apply, while other jobs of the run still run. The delete and
the clear of a plan start only when no job and no apply runs on the dataset.

The plan reads no state of the run, so a job that failed in the run is in the next plan
again. The loop starts a job with one hash only one time in a run. The run ends when a
plan holds no delete, no clear and no job that the loop can start, and no job runs.

### A job that waits

A selection gives one of three answers for a node: yes, no, or not final. A job that
is not applied can still create a node or set a free value, and that can change an
answer. See [selection](selection.md).

The engine creates a job only when every answer of its selections is final. Without
this rule, a job runs on inputs that change later in the same run. So a run deletes no
node that the same run created.

For example, `well_table` takes a well and the list of the tables of `measure` in the
well. The job of a well waits until each job that can add a table to the list is
applied, or has a final reason for no job.

The engine decides which jobs a job waits for. No field of a task or of a step says it.
An engine can wait for more jobs than the answer needs. The plan states the number of
waiting candidates of each step, and names none of them.

### The closed step

A step is closed when two conditions hold:

- each step that a selection of the step names is closed,
- each candidate of the step has an applied job, or is a blocked candidate or a refused
  candidate with a final answer.

A closed step gets no new job and no new node in the run. A scan is always closed,
because a run starts no probe. When each step that the selections of a job name is
closed, every answer of the job is final.

A failed job is not applied, so its step stays open. Each job that waits for the failed
job waits until the end of the run.

### The current node

A node of a job is current when the workflow requires a job with the hash of that job.
A node of a scan is current when the workflow holds the scan. A node of a job is no
longer current in four cases:

- the user changes a parameter or the version of the task,
- the primary selection no longer selects the primary node of the job,
- a selection selects other nodes, for example one more table in a list,
- the workflow no longer has the step.

A user loses each node that is not current. A run deletes the node when the answer is
final. Then the engine follows the records. The engine deletes each node that a job
created from a deleted node, and each node inside a deleted node.

A user also loses the old node when the new node does not come. The run deletes the old
node before the job of the new node runs, because the new node can have the same path.
That job can fail, or the engine can refuse it. The run keeps no node that the workflow
does not require.

For example, the user changes a parameter of `segment`. The run deletes the 384 labels,
the 384 tables that `measure` created from them, and the 96 tables that `well_table`
created from these.

### The preview

A user must know what a run deletes before the run starts. The preview is what the
engine returns for a workflow and a dataset, from the records as they are now. The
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
  "deleted": [{"path": "import.zarr"}, {"path": "import.zarr/0"}],
  "overwrite": [{"path": "plate/A1/0.zarr"}, {"path": "plate/A1/0_nuclei.zarr"}],
  "maybe_overwrite": [],
  "not_seen": [{"path": "plate/H12/1.zarr"}],
  "foreign": []
}
```

In this example, the user changed a parameter of `convert` and removed the scan of an
import.

The preview holds the state of each step, as the first plan of a run states it (U1).
A later step can have more jobs in the run than the preview states. When `jobs`,
`exist` and `waiting` of a step are zero and `blocked` is not zero, the step has a
wrong selection. The run creates no node for that step.

The preview names the nodes that a run deletes, in five groups. A node is in one group
only.

- **Deleted.** No job creates the node again. For example, the workflow no longer has
  the step or the scan of the node.
- **Overwrite.** The job of the node runs again: the workflow requires a job of the same
  step on the same primary node.
- **Maybe overwrite.** An answer of a selection of the job of the node is not final. A
  run can delete the node.
- **Not seen.** The job of the node runs again, and the node comes from a node of a
  scan that the last probe did not return. The job can fail, for example when the raw
  files are in an archive. See [scan](scan.md).
- **Foreign.** The node is a foreign node, and its path is inside the folder of a node
  that the run deletes. The run removes its data, and no job creates that data again.
  See [delete](delete.md).

A node that a job created from a node of a group is in the same group. "The job runs
again" does not promise a new node, because the job can fail.

The preview does not bind a run. A run plans from the records as they are when the run
starts.

### What does not stop a run

A failed job does not stop the other jobs of the run. The apply runs on the job results
that exist, and the next plan holds each job that is ready.

For example, `segment` fails on 2 of the 384 images, and both images are in the well
`B3`. The 2 jobs of `measure` for these images wait, and so does the job of
`well_table` for the well `B3`. The other 95 wells get their table.

| step | done | failed | waiting | closed |
| --- | --- | --- | --- | --- |
| `segment` | 382 | 2 | 0 | no |
| `measure` | 382 | 0 | 2 | no |
| `well_table` | 95 | 0 | 1 | no |

Only a failure of the framework stops a run: a system task fails, or a process cannot
start. A run has no limit for the number of failed jobs.

### The end of a run

A run is incomplete only when a second run of the same workflow can change the dataset.
A run ends in one of three states.

- **Complete.** Every step is closed in the last plan of the run.
- **Incomplete.** At least one step is not closed in the last plan: a job failed, or
  the apply refused a changeset of a job.
- **Stopped.** The framework failed, or a user stopped the run. See
  [runner](runner.md) for the cancel.

A blocked candidate and a refused candidate do not make a run incomplete. A second run
gives the same answer for them, and changes nothing. After a complete run, a second run
of the same workflow starts no job and deletes no node.

A run reports the number of nodes that the delete removed. A run also reports the
counts of each step:

- the jobs of the run that ended with a job result,
- the failed jobs of the run,
- the changesets that the apply refused,
- the state of the step in the last plan: the applied jobs, the waiting candidates, the
  blocked candidates, the refused candidates, and if the step is closed.

The engine reports facts. A blocked candidate names its primary node and the node
argument that got no node. The engine does not say if a failed job or a mistake in the
workflow is the cause.

## Examples

[`mock/examples/rounds.py`](../mock/examples/rounds.py), one script for every
OME-Zarr version. The script holds only records. It takes the part of the loop, of the
harness and of the apply, and opens no file. It does four runs: a run with a failed job,
the run that continues the work, a run that changes nothing, and a run after a new
parameter.

The plan of the mock waits for more jobs than an answer needs: a job that takes a list
waits until each step that its selection names is closed.

```
uv run python -m mock.examples.rounds
```

The examples of the plan and of the preview are checked against the `Plan` model and
the `Preview` model.

```
uv run pytest tests/test_documents.py
```
