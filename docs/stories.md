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
