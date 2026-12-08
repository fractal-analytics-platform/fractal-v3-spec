# Changelog

This file lists what changed in the specification between two tagged versions, in a few
lines for each version. A person writes it for a person. An entry says what an
implementer must do in another way, and names the document.

## Unreleased

- **The provenance holds the node reference of each input.** `primary` gains `path` and
  `id`. An entry of `secondary` is an object with `node`, `path` and `id`, and no longer
  a hash. The hash of a job is the hash of the provenance without `path` and `id`, so
  the hash of a job with a secondary node changes. See [changeset](docs/changeset.md)
  and [node](docs/node.md).
- **The loop can start an apply while other jobs still run.** It then starts the jobs
  that are ready next to them. A loop that waits for every job of a plan is also
  correct. See [run](docs/run.md).
- **A delete or a clear waits for the jobs and for each job result.** Until then, the
  loop starts nothing from that plan. A run ends only when no job result waits. See
  [run](docs/run.md).
- **A list can gain a node while a job runs.** Before, no list changed while a job ran.
  No node leaves a list while a job runs. A task reads a document again after an error
  of the file system. See [task](docs/task.md).
- **The apply replaces the document of a list in one operation.** In 0.5, the apply
  writes the acquisition in the plate before the image in the well. See
  [apply](docs/apply.md).
- **Before a delete of a user, the server applies each waiting job result.** See
  [server](docs/server.md).
- **Two jobs that name one node reference.** At most one is applied, and the node can
  hold the data of the refused job. See [apply](docs/apply.md).
- **The loop requests a plan when the records change.** The documents no longer use the
  word "round", and the loop writes the counts after each plan and at the end of the
  run. See [run](docs/run.md).

## 0.1.0a0

The first tagged version.
