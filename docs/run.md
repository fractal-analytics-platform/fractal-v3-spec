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
job is the rule and not the exception. A later run must make only what is absent. At the
end of a run, no node must have a provenance that the workflow does not ask for
(principle 3).

This chapter defines the plan, the valid node, the frozen job, the order of a run, the
preview and the end of a run. The [records of a run](run-records.md) are what the loop reads and
writes in the database.

## Mechanism

### The plan and the loop

The engine has two parts: the plan and the loop.

The plan is a function on documents. It takes the workflow, the task definitions, the
dataset record and the node records. It gives the nodes to delete and the jobs to run,
for one step. The plan opens no file and reads no state of a run. So the server can
show a plan with no run. The plan reads only records, so it is the same in 0.x and in
1.x.

The loop orders a run. The loop asks for a plan, starts the delete, the jobs and the
apply, and then asks for the next plan with the new records.

### When the engine makes a job

The engine decides from the node records, and from no list of the jobs that ran. A
person can move a dataset to another server. That server has the disk and the records,
and no such list.

For a step, the selections give the nodes of each job, and the arms give its parameters.
Each of these jobs gives one provenance: the step, the task with its version, the values
of the parameters, and the inputs. The engine makes no job while a node with this
provenance exists. The engine compares these four things and nothing else (principle 9).

So a later run of the same workflow makes only the jobs that have no node. A job that
failed has no node, and the later run makes it again. Fractal needs no command to try a
job again.

A person can delete a node outside a run, see [delete](delete.md). Then the node is
absent, and the later run makes its job again.

A run request can name a converter step that runs again. Then the engine makes its job
also when a node with the provenance exists, see [converter](converter.md).

The engine does not make a job in five cases. The plan names each one.

- A node with the provenance of the job exists.
- The job is a frozen job. See below.
- The job is a skipped job: a `skip` arm holds for its primary node, or a `skip` arm
  of an earlier step left the job with no input. See [workflow](workflow.md).
- The job is a blocked job. See [selection](selection.md).
- The engine refuses the job. See [selection](selection.md).

### The valid node

A node of a step is valid when a job that the workflow asks for now gives the provenance
of the node. A node is no longer valid in five cases:

- the user changes a parameter or the version of the task,
- the primary selection no longer gives the primary node of the job,
- a selection gives other inputs, for example one more label in a list,
- a `skip` arm now holds for the primary node,
- the workflow no longer has the step.

A run deletes each node that is not valid. Then the engine follows the records. It
deletes each node that a job made from a deleted node, and each node inside a deleted
node, until it finds no more.

A provenance names its inputs by their paths. A node that a job makes again at the same
path gives the same provenance to a later job. So without this rule, a table stays when
its label is made again.

For example, the user changes a parameter of `segment`. The plan deletes 10,000 labels,
the 10,000 tables that `measure` made from them, and the 96 tables that `well_table`
made from these.

### The frozen job

A run does not delete a kept node, see [node](node.md). A kept node comes from other
nodes: the nodes that its job took, and the node that holds it. A kept label is wrong
when a run makes its image again.

So the engine walks from each kept node to the nodes that it comes from, and from these
nodes again. Every job on the walk is a frozen job, and the job of the kept node is a
frozen job too. Two nodes with the same provenance are nodes of one job. The engine
does two things for a frozen job:

- it deletes no node of the job,
- it does not make the job again for the same primary node.

The engine freezes a job and not a step. For example, `illumination` has one job for
each of 10,000 images, and a person keeps the label of one image. The user changes a
parameter of `illumination`. One job is frozen, and the run makes the other 9,999
images again.

So a part of the dataset can have the old parameters. Each node still states its true
provenance. The nodes of a frozen job are exempt from principle 3, as the kept node is.

A job with many nodes is frozen as a whole. For example, one `convert` job made every
image of the plate, so one kept label freezes the `convert` job. Then a new parameter
of `convert` makes no node again, and the preview names the frozen job.

The frozen job is provisional. The team did not confirm this rule yet.

### The order of a run

Before the first step, the engine gives a plan with the nodes of the steps that the
workflow no longer has. The loop starts the delete for them.

Then, for each step in the order of the workflow, the loop does five things.

1. **Plan.** The engine gives the plan of the step, from the records as they are now.
2. **Delete.** The [delete](delete.md) removes the nodes of the plan. The server removes
   their node records.
3. **Refill.** The harness runs each refill of the plan, and the apply runs on their
   job results. A refill makes a buried node again, see [bury](bury.md).
4. **Jobs.** The harness runs each job of the plan.
5. **Apply.** The [apply](apply.md) runs on the job results of these jobs. The server
   adds the new node records.

After the last step, a complete run buries the nodes of the temporary
steps, see [bury](bury.md).

The engine makes a job when it knows the node of each node argument of the job. Today
the engine knows a node only from its node record, and a node has a node record only
after an apply. So today a plan holds the jobs of one step, and the next plan comes
after the apply.

The engine also cannot know every delete at the start of a run. For example,
`well_table` makes one table from all the labels of a well. In run 1, `segment` fails
on 1 of 4 images, and the table comes from 3 labels. In run 2, the table is valid until
`segment` makes the 4th label. So the plan of a step comes after the earlier steps.

A run never returns to an earlier step, because a step depends only on earlier steps.
The jobs of one plan do not depend on each other, because a task only creates nodes. So
the jobs of one plan can run at the same time.

### The preview

A user must know what a run deletes before the run starts. The preview is what the
engine gives for a workflow and a dataset, from the records as they are now. The preview
needs no run and changes nothing.

For each step, the preview gives the number of jobs and of refills of the plan (U1). This number is
from the records as they are now, so a step after a step with jobs can have more jobs
in the run. For each step, the preview also names four groups.

- **Frozen.** The frozen jobs that the workflow asks for with another provenance. Each
  one names its primary node and its kept node.
- **Deleted.** The nodes that a run deletes, with no job after the delete. The workflow
  no longer has the step, or it asks for no job on the primary node.
- **Overwrite.** The nodes that a run deletes, and whose job runs again. The workflow
  asks for a job of the same step on the same primary node.
- **Maybe overwrite.** The nodes that a run can delete. Their job then runs again, or
  the primary selection no longer gives their primary node.

The engine follows the records, as a run does. A node that the engine finds this way
takes the group of the node that it comes from. A node of a frozen job is in no group.

The fourth group is a limit, and not a list of sure deletes. A new node can change the
inputs of a job, and only the task decides which nodes it makes. A new node can change
only a node argument that takes a list of nodes or that is optional. So the group holds
the nodes of a step where such a node argument reads a step with jobs in this run. In
the example above, the table of `well_table` is in this group before run 2. A predicate
on the derived nodes can also read a step with jobs in this run. Then the group holds
the nodes of the step of the predicate.

"The job runs again" does not promise a new node. The job can fail, and it can be a
blocked job.

The preview does not bind a run. A run plans from the records as they are when the run
starts. The server can show the preview to the user before a run. For example, a person
keeps the label of image `0`, and the user changes a parameter of `segment`. The preview
names one frozen job, and two labels in the group "overwrite". The user removes the
kept mark, or starts the run for the other two images.

### What does not stop a run

A failed job does not stop the other jobs of its plan. The apply runs on the job results
that exist. A step with failed jobs does not stop the run. The run continues with the
next step, on the nodes that exist. A later job that needs an absent node is a blocked
job.

For example, `segment` fails on 12 images of 10,000. The step `measure` takes the image
and its label. The step `aggregate` takes the table of `measure`.

| step | jobs | result |
| --- | --- | --- |
| `segment` | 10,000 | 9,988 done, 12 failed |
| `measure` | 10,000 | 9,988 done, 12 blocked |
| `aggregate` | 9,988 | 9,988 done |

Only a failure of Fractal itself stops a run: the delete fails, the apply fails, the
bury fails, or a process cannot start. A run has no limit for the number of failed jobs.

### The end of a run

A run ends in one of three states.

- **Complete.** No job is failed, blocked or refused, and the apply refused no
  changeset.
- **Incomplete.** At least one job is failed, blocked or refused, or the apply refused
  a changeset.
- **Stopped.** Fractal itself failed, or a person stopped the run. See
  [runner](runner.md) for the cancel.

A skipped job and a frozen job do not make a run incomplete. A `skip` arm and a kept
mark are choices of a person.

A run gives the counts of each step:

- the nodes that the delete removed,
- the refills that ran,
- the jobs that ended with a job result,
- the failed jobs,
- the jobs that the engine did not make, because their nodes exist,
- the frozen jobs, the skipped jobs, the blocked jobs and the refused jobs,
- the changesets that the apply refused.

Fractal reports facts. A blocked job names its primary node and the node argument that
got no node. Fractal does not say if a failed job or a mistake in the workflow is the
cause, because Fractal cannot know what a failed job would make.

## Witness

[`mock/witnesses/run_05.py`](../mock/witnesses/run_05.py) and
[`mock/witnesses/run_1x.py`](../mock/witnesses/run_1x.py), one script for each OME-Zarr
version.

```
uv run python -m mock.witnesses.run_05
uv run python -m mock.witnesses.run_1x
```
