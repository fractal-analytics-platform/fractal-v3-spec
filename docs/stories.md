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
