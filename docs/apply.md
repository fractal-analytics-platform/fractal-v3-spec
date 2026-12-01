# Apply changesets

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/apply/common.py) | every version | `ApplyResult`, `Refusal` | [`apply-result`](../schemas/apply-result.schema.json) |

The apply reads the job results of the [changeset](changeset.md) chapter and creates
the node records of the [node](node.md) chapter.

## Purpose

A task only reports a new node in a changeset (T2). A new node must be part of the
dataset before a later job can select it. The apply does what the changeset states.

This chapter defines the system task apply changesets, named the apply for short, and
the apply result. The apply is a system task: a job of the framework that runs where the
dataset is. The apply lists each new node in the node that holds it and creates its node
record. The apply result is what one apply returns to the server.

The implementer of the apply implements this chapter.

## Mechanism

### One apply at a time

The apply runs on the job results of a set of jobs, after every job of the set has
ended. Only one apply runs at a time for a dataset, and a task writes no list. So only
one writer changes the lists.

The apply receives four inputs: the id of the run, the ids of the jobs of the set, the
dataset record, and the node records of the dataset. The apply reads the job result of
each job that has one, and opens no other file of the folder of the run. A job that
fails has no job result, so the apply does not read it. The apply reads the job results
in the order of their primary nodes, by path and then by id.

A run can stop after the jobs of a set end and before the apply of the set. The job
results of the set stay on disk, in the folder of that run. A later run starts the apply
with the id of the run that stopped and the ids of these jobs. So a run that stops
loses no job that ended.

The apply opens files, so the apply runs where the dataset is. The server opens no file
of the dataset, and receives the apply result.

### One changeset

For each changeset, the apply does three steps.

1. **Check.** The node that the new node goes inside must have a node record, or an
   earlier changeset of the same job created it. The new node must be on disk, in the
   OME-Zarr version of the dataset, and must not have a node record already. The other
   checks depend on the version.
2. **List.** The apply writes the new node in the list of the node that holds it. The
   apply writes on that node only. The apply writes nothing when the list names the new
   node already. So the apply can run again on the same job results, with the same node
   records, and the disk does not change.
3. **Record.** The apply creates the node record of the new node from the changeset: the
   node reference, the type, the name, the parent and the Fractal trait. The apply
   takes the provenance and the job mark from the job result. The parent is the node
   that holds the new node. A 0.5 changeset has no type and no Fractal trait: the role
   fixes both. A label has the type `label` and the role `label`.

The apply refuses a changeset that fails a check. The apply checks every changeset of a
job before the apply lists one node of the job.

The user loses every node of a job when the apply refuses one of its changesets. The
apply refuses every changeset of that job. Then no node record has the provenance of the
job, and a later run creates the job again.

After a refusal, the apply continues with the next job.

In the check, the apply accepts a new node that has a buried node record with the
provenance of the job. The job is a refill: the apply lists the node again and removes
its node record from the graveyard, see [bury](bury.md).

The apply also refuses two jobs of its set that name the same folder for a new node.
The data at that folder can come from both jobs.

### The apply result

The apply result has two lists: the new node records, and the refusals. A refusal names
the step and the primary node of the job, the folder of the new node and the reason. The
server adds the node records to its records. The apply result has no absolute folder.

### OME-Zarr 0.5

0.5 lists each role in its own way, so the apply has one rule for each type of
changeset. The list of rules is closed. A rule fixes three facts: the node that the new
node goes inside, the folder of the new node, and what its document must have under
`ome`.

| type | goes inside | folder | the document has |
| --- | --- | --- | --- |
| `add_plate` | the dataset | free, and inside no node | `plate` |
| `add_well` | a plate | `<plate>/<row>/<column>` | `well` |
| `add_image` | a well | `<well>/<name>` | `multiscales`, and no `image-label` |
| `add_image` | the dataset | free, and inside no node | `multiscales`, and no `image-label` |
| `add_label` | an image | `<image>/labels/<name>` | `image-label` |
| `add_table` | an image, a well or a plate | `<node>/tables/<name>` | nothing of 0.5 |

Each rule writes in one list.

- **A plate, or an image at the root.** The apply adds an entry to `nodes` in
  `fractal_dataset.json`.
- **A well.** The name of a well is `<row>/<column>`, for example `A/1`. The apply adds
  the well to `wells` in the metadata of the plate. The apply adds the row to `rows` and
  the column to `columns` when they are absent.
- **An image in a well.** The apply adds the image to `images` in the metadata of the
  well. When the changeset has the free value `acquisition`, the entry gets it.
- **A label.** The list of the labels of an image is the group `<image>/labels`. The
  apply creates that group for the first label and adds the name of the label to it.
- **A table.** 0.5 defines no table. The apply lists a table in the group
  `<node>/tables`, in the attribute `tables`, as Fractal v2 does. A 0.5 reader ignores
  the group.

```
plate.zarr/A/1/0/labels/zarr.json      "labels": ["nuclei"]
```

The apply, and not the task, writes each list, because two jobs can each add a node to
one list. So a task writes the metadata of a plate with no well, and the metadata of a
well with no image. The dataset is valid 0.5 after the apply. Between a job and its
apply, a new plate lists no well, and 0.5 requires one.

### OME-Zarr 1.x

1.x lists every node in the same way, so the apply has one rule for every changeset. The
new node can go inside any collection of the dataset. The document of the new node must
have the id and the type that the changeset states.

The apply adds one entry to the `nodes` of the collection. The path of the entry is
relative to the folder of the collection. A list names a node when an entry has the
path of the node. An entry with that path and another id is a refusal.

```json
{
  "type": "multiscale",
  "id": "9d64ac2c-9a8c-4208-8b61-ca8921561ba2",
  "name": "nuclei",
  "path": {"type": "zarr", "format": "relative", "href": "0_nuclei.zarr"}
}
```

## Witness

[`mock/witnesses/apply_05.py`](../mock/witnesses/apply_05.py) and
[`mock/witnesses/apply_1x.py`](../mock/witnesses/apply_1x.py), one script for each
OME-Zarr version.

```
uv run python -m mock.witnesses.apply_05
uv run python -m mock.witnesses.apply_1x
```
