# Changelog

This file lists what changed in the specification between two tagged versions, in a few
lines for each version. A person writes it for a person. An entry says what an
implementer must do in another way, and names the document.

## Unreleased

- **`applied` is a state of a job record.** The job record and the probe record lose
  the field `applied`. The state of a record is `submitted`, `running`, `failed`, `done`,
  `refused` or `applied`. A job update keeps four states, and changes only a record that
  is `submitted` or `running`. See [records of a run](docs/run-records.md).
- **The hash of a node comes from the job, the path and the id.** Before, it came from
  the job, the output and the path key. The hash of each node that a job created
  changes. The hash of a node of a scan stays the same. See [node](docs/node.md).
- **No record and no document stores `key`.** The node record, the node line, the
  Fractal block and the provenance trait lose the field. The `key` of an `add_value`
  changeset stays. See [node](docs/node.md) and [changeset](docs/changeset.md).
- **The job has no field `exact`.** The harness computes the hash of a node without the
  list of the exact outputs. See [task](docs/task.md).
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

- **The runner has four operations.** Start jobs, state of jobs, cancel jobs and system
  task. The start and the cancel take a set of jobs. The loop requests the state of the
  jobs, and the runner writes nothing in the database. See [runner](docs/runner.md).
- **A job update has `started` and `ended`.** Before, it had one `time`. A job update
  holds the state of a job at the time of the request. See [runner](docs/runner.md).
- **The runner runs one system task at a time for a dataset.** A later system task
  starts after each earlier one has ended. The operation takes the name of the dataset.
  See [runner](docs/runner.md).
- **One table states each system task for the loop and the server.** See
  [server](docs/server.md).
- **The loop has nine reads and eight writes, in two tables.** The new read is the
  waiting job results of the dataset, of every run. "End an apply" takes the id of
  each job of the apply input. The server creates the run record. See
  [records of a run](docs/run-records.md).
- **The clear result is the same on a second clear.** See [clear](docs/clear.md).
- **The run record has no field `request`.** The run request holds only the name of the
  dataset, and the run record has it in `dataset`. See
  [records of a run](docs/run-records.md).

## 0.1.0a0

The first tagged version.
