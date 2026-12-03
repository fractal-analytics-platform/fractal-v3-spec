# Stories

The team wrote the stories, for the user of a workflow, the task developer and the user
of the UI. A story says what a user needs. The stories are the requirement of the
specification from outside.

This file does not say how Fractal works. The chapter pages do. For each story this
file holds three parts:

- the text of the team, word for word,
- the chapters that serve the story,
- what differs, only when Fractal does not serve the text in full.

Not every chapter has a story. A chapter can exist because another chapter needs
it. The [overview](README.md) names every chapter.

## Task Dev stories

### T1 - Nodes as task input(s)

> A task dev needs to build a task that takes one or more nodes as input, some of them
> optional, and produces a new node as output.
> Examples: everything.

**Served by** [task](task.md) for the input, and [changeset](changeset.md) for the new
node.

### T2 - Nodes as task output(s)

> The dev decides where the output is attached - relatively to the inputs: inside a
> collection input declared writable, or under any collection below it.
> The output records the provenance information (including the inputs it was computed
> from).
> Examples of this story are a segmentation (image in, label attached to secondary input
> out), an illumination correction (raw image in, corrected image beside it under the
> well), and a measurement (image and label in, optional roi table, table attached to
> secondary input out).

**Served by** [changeset](changeset.md) for what the task returns, and [apply](apply.md)
for what the framework does with it.

### T3 - Build structure from data outside the dataset

> A task dev needs to build a task that reads data the dataset does not contain and
> creates a whole subtree of nodes, so nothing about the output is known before it runs.
> Run again after the source data has grown, the task keeps the nodes that already exist,
> creates only the new ones, and reports the existing ones as kept and the new ones as
> created.
> An example of this story is a converter (input an acquisition directory given as a
> parameter, output a plate, its wells and their images).
> Note: We may end up marking this task as special, e.g. by a "converter" label. TBD.

**Served by** [scan](scan.md) for the scan task and the scan result,
[converter](converter.md), and [apply](apply.md) for the plate, the well and the image
in 0.5.

**Differs:** the task reports no node as kept. A scan task returns each node that it
sees, and the scan result names the new nodes and the number of nodes that are the same.

### T4 - Declare parameters with a schema

> A task dev needs to declare the task's parameters with a schema so that invalid values
> are refused before anything runs, with the schema's own message.
> The task must still validate its parameters when it runs.
> Note: We may be validating the same JSON payload three times (runtime via Pydantic
> model, submission time via jsonschema in Python, UI via ajv in JavaScript). The
> intermediate one is the least relevant - if we need to drop one.

**Served by** [task](task.md) for the schema and for the job that the engine refuses.

### T5 - Declare what an input is, not where it comes from

> A task dev needs to declare what each input accepts in terms of the data itself (its
> type and metadata), and which input the task runs once per, without knowing any
> workflow or step name.
> Which node actually fills the input is decided by the Fractal User when wiring the
> workflow.
> An example of this story is an aggregation task that accepts any measurement table
> under a plate, whichever step produced it.
> Note: Complex use cases (similar to V2 init+compute compound tasks) may use virtual
> nodes for inter-step communication, but the task itself does not need to know where
> the input nodes come from.

**Served by** [task](task.md) for what a node argument accepts, and
[selection](selection.md) for the node that a step selects for it.

### T9 - Handle task failure

> A typical task dev needs to use Fractal tooling that converts failure into a message a
> runner can understand.
> More advanced usage may include a successful outcome augmented with additional
> information (that is, a structured version of what in V2 are the highlighted WARNING
> logs).
> Anything the task wrote before failing must not count as a result, and nothing is
> retried on the task's behalf.

**Served by** [task](task.md) for the error text of a failed job, and
[changeset](changeset.md) for the warnings.

### T10 - The contract is files, not a library

> A task dev needs to be able to write a task without the Python library, as long as it
> reads the same inputs, writes its outputs in the same way, and reports its result in
> the same way.
> An example of this story is a task written in Rust, or a shell script around an
> existing tool.

**Served by** [task](task.md) for the command and the two documents, and
[task package](task-package.md) for the manifest and the task library.

### TD2 - Annotate without changing

> a QC task attaches its verdict as a small child node, and a later step includes or
> excludes nodes by it.

**Served by** [changeset](changeset.md) for the node that holds the verdict, and
[selection](selection.md) for the predicates on the derived nodes.

## Fractal User stories

### W1 - Run a workflow on an empty dataset

> A Fractal User needs to run a workflow of several steps on a dataset that holds
> nothing yet.
> An example of this story is convert, correct, segment and measure on a plate of two
> wells.

**Served by** [server](server.md) for the registration of the dataset, [scan](scan.md)
for the scan request before the first run, [converter](converter.md), and
[run](run.md).

### W4 - Continue after a change Fractal cannot see

> A Fractal User needs to keep working after something changed that no run recorded: a
> result edited in another tool, a file a step reads replaced in place, an acquisition
> that grew.
> The user tells the next run which results are stale (invalidate); everything computed
> from them is redone, and nothing is deleted.
> An example of this story is that a user manually proofreads a label, measurements are
> now invalid. A user can manually mark the result/step as stale then re-runs the
> measurement again.

**Served by** [delete](delete.md) for the delete that a user starts, [scan](scan.md)
for the scan request, and [run](run.md) for the job that the next run creates again.

**Differs:** the user marks no result as stale. The user deletes the nodes that a job
created from the changed result, and the next run creates them again. For an
acquisition that grew, the user sends a scan request. Fractal sees a file that was
replaced in place only when a unit or a parameter shows it.

### W8 - Mark a workflow step as "temporary"

> A Fractal user may mark some steps as "temporary". This means that its output is only
> useful for other subsequent steps, and then will be removed to save disk space.
> After marking a step as temporary, and after the workflow execution completes, a
> cleanup starts where: all nodes directly created by this step are marked as "dead"
> (different from W7), and their on-disk data is removed (similar to W7).
>
> Context: This has to do with what V2 calls "overwrite" or "in-place edits".
> Example: Step 7 creates a table, step 8 creates a new edit of the table (by adding
> column "abc"). Marking step 7 as temporary removes the temporary table (the one
> without the "abc" column).

**Served by** [clear](clear.md).

**Differs:** the clear runs in the run, when each step that can take the nodes is
closed, and not after the run.

### WD1 - Tune on one well, then run on the rest

> the tuned well is not done twice.

**Served by** [workflow](workflow.md) for a second step with other parameters, and
[node](node.md) for the hash, which holds no step.

### WD3 - New wells arrive

> the user invalidates the conversion, and only the new wells are converted and
> processed.

**Served by** [scan](scan.md) for the scan request, and [converter](converter.md).

## Fractal User UI stories

### U1 - See what a path selects before running

> A Fractal User writing a step's inputs picks types, attributes and steps from what the
> dataset holds, and sees beside each hop how many nodes it yields per primary input.
> The count says where to stop: one node per primary input, or at least one where the
> task declared many; before submitting a run, the user also sees how many jobs each
> step would execute and which jobs a declared-stale job would take out of the set, and
> nothing runs.

**Served by** [selection](selection.md) for the selection counts, and [run](run.md) for
the preview.

**Differs:** the preview states the jobs that are ready in the first plan. A later step
can have more jobs in the run. No job is declared stale.
