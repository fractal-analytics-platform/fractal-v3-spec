# Run

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/run/common.py) | every version | `Plan`, `JobNotMade`, `FrozenJob` | [`plan`](../schemas/plan.schema.json) |
| | | `Preview`, `StepPreview` | [`preview`](../schemas/preview.schema.json) |
| | | `StepCounts` | [`step-counts`](../schemas/step-counts.schema.json) |

The shapes are the same for every OME-Zarr version. The run uses the
[workflow](workflow.md), the [selection](selection.md), the job of the [task](task.md)
chapter, the [apply](apply.md) and the [delete](delete.md).

## Purpose

A user submits a workflow for a dataset. A step can have thousands of jobs, so a failed
job is the rule and not the exception. A later run must create only what is absent. At
the end of a run, no node must have a provenance that the workflow does not require
(principle 3).

This chapter defines the plan, the current node, the frozen job, the order of a run, the
preview and the end of a run. The [records of a run](run-records.md) are what the loop
reads and writes in the database. The implementer of the engine implements this
chapter.

## Mechanism

### The plan and the loop

The engine has two parts: the plan and the loop.

The plan is a function on documents. The plan takes the workflow, the task definitions,
the dataset record and the node records. The plan returns the nodes to delete, the
refills and the jobs to run, for one step. The plan opens no file and reads no state of a run. So the server can
show a plan with no run. The plan reads only records, so it is the same in 0.5 and in
1.x.

The loop orders a run. The loop requests a plan, starts the delete, the refills, the
jobs and the apply, and then requests the next plan with the new records.

### When the engine creates a job

The engine decides from the node records, and from no list of the jobs that ran. The
reason is a dataset that a user moves to another server. That server has the disk and
the records, and no such list.

For a step, the selections select the nodes of each job, and the arms set its
parameters. Each of these jobs has one provenance: the step, the task with its version,
the values of the parameters, and the inputs. The engine creates no job while a node
with this provenance exists. The engine compares these four values and nothing else
(principle 9).

This rule reads the records and not the data. A node exists when its node record
exists. A job also needs the data of each node that it takes. When the data of such a
node is absent, the engine first creates the job of that node again, see
[bury](bury.md).

So a later run of the same workflow creates only the jobs that have no node. A job that
failed has no node, and the later run creates it again. To try a failed job again, the
user starts a run.

A user can delete a node outside a run, see [delete](delete.md). Then the node is
absent, and the later run creates its job again.

A run request can name a converter step that runs again. Then the engine creates its job
also when a node with the provenance exists, see [converter](converter.md).

A candidate of a step is a node that the primary selection selects and that the
`exclude` of the step does not take out, see [workflow](workflow.md). For each
candidate, the step has a job, or the plan names the reason for no job. The plan has
four reasons:

- **The node exists.** A node with the provenance of the job exists.
- **Frozen.** The job is a frozen job. See below.
- **Blocked.** A required node argument gets no node. See [selection](selection.md).
- **Refused.** The engine refuses the job. See [selection](selection.md).

A node that is not a candidate has no job and no reason.

### The current node

A node of a step is current when a job that the workflow requires now has the provenance
of the node. A node is no longer current in five cases:

- the user changes a parameter or the version of the task,
- the primary selection no longer selects the primary node of the job,
- a selection selects other inputs, for example one more label in a list,
- the `exclude` of the step now holds for the primary node,
- the workflow no longer has the step.

A run deletes each node that is not current. Then the engine follows the records. The
engine deletes each node that a job created from a deleted node, and each node inside a
deleted node, until the engine finds no more.

A provenance names its inputs by their paths. With a node that a job creates again at
the same path, a later job has the same provenance. So without this rule, a table stays
when its label is created again.

For example, the user changes a parameter of `segment`. The plan deletes the 384
labels, the 384 tables that `measure` created from them, and the 96 tables that
`well_table` created from these.

### The frozen job

A run does not delete a kept node, see [node](node.md). A kept node comes from other
nodes: the nodes that its job took, and the node that holds it. A kept label is wrong
when a run creates its image again.

So the engine walks from each kept node to the nodes that it comes from, and from these
nodes again. Every job on the walk is a frozen job, and the job of the kept node is a
frozen job too. Two nodes with the same provenance are nodes of one job. The engine
follows two rules for a frozen job:

- the engine deletes no node of the job,
- the engine does not create the job again for the same primary node.

The engine freezes a job and not a step. For example, `segment` has one job for each of
the 384 images, and a user keeps the label of one image. The user changes a parameter
of `segment`. One job is frozen, and the run creates the other 383 labels again.

So a part of the dataset can have the old parameters. Each node still states its true
provenance. The nodes of a frozen job are exempt from principle 3, as the kept node is.

A job with many nodes is frozen as a whole. For example, one `convert` job created every
image of the plate, so one kept label freezes the `convert` job. Then a new parameter
of `convert` creates no node again, and the preview names the frozen job.

### The order of a run

Before the first step, the engine returns a plan with the nodes of the steps that the
workflow no longer has. The loop starts the delete for them.

Then, for each step in the order of the workflow, the loop does five actions.

1. **Plan.** The engine returns the plan of the step, from the records as they are now.
2. **Delete.** The [delete](delete.md) removes the nodes of the plan. The server removes
   their node records.
3. **Refill.** The harness runs each refill of the plan, and the apply runs on their
   job results. A refill creates a buried node again, see [bury](bury.md).
4. **Jobs.** The harness runs each job of the plan.
5. **Apply.** The [apply](apply.md) runs on the job results of these jobs. The server
   adds the new node records.

After the last step, a complete run buries the nodes of the temporary steps, see
[bury](bury.md).

The engine creates a job when the engine knows the node of each node argument of the
job. The engine knows a node only from its node record, and a node has a node record
only after an apply. So a plan holds the jobs of one step, and the next plan comes
after the apply.

The engine also cannot know every delete at the start of a run. For example,
`well_table` creates one table from all the tables of `measure` in a well. In run 1,
`segment` fails on 1 of 4 images, and the table of the well comes from 3 tables. In run
2, the table of the well is current until `measure` creates the 4th table. So the plan
of a step comes after the earlier steps.

A run never returns to an earlier step, because a step depends only on earlier steps.
The jobs of one plan do not depend on each other, because a task only creates nodes. So
the jobs of one plan can run at the same time.

### The preview

A user must know what a run deletes before the run starts. The preview is what the
engine returns for a workflow and a dataset, from the records as they are now. The
preview needs no run and changes nothing.

For each step, the preview states the number of jobs and of refills of the plan (U1).
This number is from the records as they are now, so a step after a step with jobs can
have more jobs in the run. For each step, the preview also names five groups.

- **Frozen.** The frozen jobs that the workflow requires with another provenance. Each
  one names its primary node and its kept node.
- **Deleted.** The nodes that a run deletes, with no job after the delete. The workflow
  no longer has the step, or the workflow requires no job on the primary node.
- **Overwrite.** The nodes that a run deletes, and whose job runs again. The workflow
  requires a job of the same step on the same primary node.
- **Buried.** The nodes of a temporary step whose data a complete run removes. See
  [bury](bury.md).
- **Maybe overwrite.** The nodes that a run can delete. Their job then runs again, or
  the primary selection no longer selects their primary node.

The engine follows the records, as a run does. A node that the engine finds this way
takes the group of the node that it comes from. A node of a frozen job is in no group.

The last group is a limit, and not a list of sure deletes. A new node can change the
inputs of a job, and only the task decides which nodes it creates. A new node can change
only a node argument that takes a list of nodes or that is optional. So the group holds
the nodes of a step where such a node argument reads a step with jobs in this run. In
the example above, the table of `well_table` is in this group before run 2. A predicate
on the derived nodes can also read a step with jobs in this run. Then the group holds
the nodes of the step of the predicate.

"The job runs again" does not promise a new node. The job can fail, and its candidate
can be a blocked candidate.

The preview does not bind a run. A run plans from the records as they are when the run
starts. The server can show the preview to the user before a run. For example, a user
keeps the label of one image, and the user changes a parameter of `segment`. The
preview names one frozen job, and 383 labels in the group "overwrite". The user removes
the kept mark, or starts the run for the other 383 images.

### What does not stop a run

A failed job does not stop the other jobs of its plan. The apply runs on the job results
that exist. A step with failed jobs does not stop the run. The run continues with the
next step, on the nodes that exist. A later candidate that needs an absent node is a
blocked candidate.

For example, `segment` fails on 2 of the 384 images. The step `measure` takes the image
and its label. The step `well_table` takes a well and the list of the tables of
`measure` in the well. The list of a well then has fewer tables, and the job of the
well still runs.

| step | jobs | result |
| --- | --- | --- |
| `segment` | 384 | 382 done, 2 failed |
| `measure` | 384 | 382 done, 2 blocked |
| `well_table` | 96 | 96 done |

Only a failure of the framework stops a run: the delete fails, the apply fails, the
bury fails, or a process cannot start. A run has no limit for the number of failed jobs.

### The end of a run

A run is incomplete only when a second run of the same workflow can change the dataset.
A run ends in one of three states.

- **Complete.** No job is failed or refused, and the apply refused no changeset.
- **Incomplete.** At least one job is failed or refused, or the apply refused a
  changeset.
- **Stopped.** The framework failed, or a user stopped the run. See
  [runner](runner.md) for the cancel.

A frozen job does not make a run incomplete. A kept mark is a choice of a user.

A blocked candidate does not make a run incomplete. The input of a blocked candidate is
absent for a reason in an earlier step:

- An earlier job failed, or the engine or the apply refused it. Then the run is
  incomplete because of that job.
- An earlier step excludes the node, or a selection selects no node. Then a second run
  does the same, and the run is complete.

The counts of a step state the blocked candidates in both cases.

A run reports the counts of each step:

- the nodes that the delete removed,
- the refills that ran,
- the jobs that ended with a job result,
- the failed jobs,
- the jobs that the engine did not create, because their nodes exist,
- the frozen jobs, the blocked candidates and the refused candidates,
- the changesets that the apply refused.

The engine reports facts. A blocked candidate names its primary node and the node
argument that got no node. The engine does not say if a failed job or a mistake in the workflow
is the cause, because the engine cannot know what a failed job would create.

## Witness

[`mock/witnesses/run_05.py`](../mock/witnesses/run_05.py) and
[`mock/witnesses/run_1x.py`](../mock/witnesses/run_1x.py), one script for each OME-Zarr
version.

```
uv run python -m mock.witnesses.run_05
uv run python -m mock.witnesses.run_1x
```
