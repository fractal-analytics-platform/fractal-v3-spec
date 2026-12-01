# Stories

The team wrote the stories, for the user of a workflow, the task developer and the user
of the UI. A story says what a person needs. The stories are the requirement of the
specification from outside.

This file does not say how Fractal works. The chapter documents do. For each story this
file holds two things:

- the text of the team, word for word,
- the chapters that serve the story.

Not every chapter has a story. A chapter can exist because another chapter needs
it. The [overview](overview.md) names every chapter.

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

### T4 - Declare parameters with a schema

> A task dev needs to declare the task's parameters with a schema so that invalid values
> are refused before anything runs, with the schema's own message.
> The task must still validate its parameters when it runs.
> Note: We may be validating the same JSON payload three times (runtime via Pydantic
> model, submission time via jsonschema in Python, UI via ajv in JavaScript). The
> intermediate one is the least relevant - if we need to drop one.

**Served by** [task](task.md) for the schema and for the job that the engine refuses.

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

## Fractal User stories

### W4 - Continue after a change Fractal cannot see

> A Fractal User needs to keep working after something changed that no run recorded: a
> result edited in another tool, a file a step reads replaced in place, an acquisition
> that grew.
> The user tells the next run which results are stale (invalidate); everything computed
> from them is redone, and nothing is deleted.
> An example of this story is that a user manually proofreads a label, measurements are
> now invalid. A user can manually mark the result/step as stale then re-runs the
> measurement again.

**Served by** [delete](delete.md) for the delete that a person starts, and [run](run.md)
for the job that the next run makes again.
