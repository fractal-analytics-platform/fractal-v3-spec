# Changelog

This file lists what changed in the specification between two tagged versions, in a few
lines for each version. A person writes it for a person. An entry says what an
implementer must do in another way, and names the document.

## Unreleased

- **The loop does not wait for every job of a plan.** The loop starts an apply on the
  jobs that have ended, and starts the jobs that are ready next to the jobs that still
  run. See [run](docs/run.md).
- **A delete or a clear waits for a new plan.** Both start only when no job runs and no
  job result waits for its apply. Until then, the loop starts nothing from that plan.
  See [run](docs/run.md).
- **A list can gain a node while a job runs.** Before, no list changed while a job ran.
  No node leaves a list while a job runs. A task reads a document again after an error
  of the file system. See [task](docs/task.md).
- **The apply replaces the document of a list in one operation.** In 0.5, the apply
  writes the acquisition in the plate before the image in the well. See
  [apply](docs/apply.md).
- **The server refuses a delete of a user while a job result waits for its apply.** See
  [server](docs/server.md).
- **Two jobs that name one folder.** The apply refuses at least one of them, and the
  node can hold the data of the refused job. See [apply](docs/apply.md).
- **The word "round" is gone.** The loop requests a plan when the records change, and
  one apply serves the jobs of every plan. See [run](docs/run.md).
- **The loop writes the counts after each plan and at the end of the run.** Before,
  after each round. See [records of a run](docs/run-records.md).
- **The architecture mock-up shows the new loop.** The loop and the runner hold no state
  of a run, and the example shows a server that goes down while a job runs.

## 0.1.0a0

The first tagged version.
