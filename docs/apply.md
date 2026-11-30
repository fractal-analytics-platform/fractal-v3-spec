# Apply changesets

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/apply/common.py) | every version | `ApplyResult`, `Refusal` | [`apply-result`](../schemas/apply-result.schema.json) |

The apply reads the job results of the [changeset](changeset.md) chapter and makes the
node records of the [node](node.md) chapter.

## Purpose

A task only reports a new node in a changeset (T2). After the jobs of a step end, each
new node must be part of the dataset, so that a later step can select it. The apply does
what the changeset asks.

This chapter defines the system task apply changesets, named the apply for short, and
the apply result. The apply is a system task: a job
of Fractal itself that runs where the dataset is. The apply lists each new node in
the node that holds it and makes its node record. The apply result is what the apply gives to the
server for one step.

## Mechanism

### One apply for one step

The apply runs once for a step, after every job of the step has ended. The apply is one
process, so only one writer changes the lists and the jobs need no lock.

The apply receives four things: the id of the run, the ids of the jobs of the step, the
dataset record, and the node records of the dataset. The apply reads the job result of
each job that has one, and opens no other file of the folder of the run. A job that
fails has no job result, so the apply does not read it. The apply reads the job results
in the order of their primary nodes, by path and then by id.

A run can stop after the jobs of a step and before the apply of the step. The job results
of the step stay on disk, in the folder of that run. A later run starts the apply with
the id of the run that stopped and the ids of these jobs. So a run that stops loses no
job that ended.

The apply opens files, so the apply runs where the dataset is, not in the server. The
server receives the apply result.

### One changeset

For each changeset, the apply does three things.

1. **Check.** The node that the new node goes inside must have a node record. The
   new node must be on disk, in the OME-Zarr version of the dataset, and must not have a
   node record already. The other checks depend on the version.
2. **List.** The apply writes the new node in the list of the node that holds it. The
   apply writes on that node only, and not on the new node. The apply writes nothing
   when the list names the new node already. So the apply can run again on the same job
   results, with the same node records, and the disk does not change.
3. **Record.** The apply makes the node record of the new node from the changeset: the
   node reference, the type, the name, the parent and the Fractal trait. The apply
   takes the provenance and the job mark from the job result. The parent is
   the node that holds the new node. A 0.x changeset has no type and no Fractal trait: the role gives both.
   A label has the type `label` and the role `label`.

A changeset that fails a check is refused. The apply lists nothing for it and continues
with the next changeset, so one wrong job does not stop the step.

### The apply result

The apply result has two lists: the new node records, and the refusals. A refusal names
the step and the primary node of the job, the folder of the new node and the reason. The server adds the node records to its records. The apply
result has no absolute folder.

### OME-Zarr 0.5

0.x lists each role in its own way, so the apply has one rule for each type of changeset.
The list of rules is closed. The specification has one rule so far, for `add_label`:

- the node that the label goes inside must be an image,
- the folder of the label must be `<image>/labels/<name>`,
- the document of the label must have `image-label`.

The list of the labels of an image is the group `<image>/labels`. The apply makes that
group for the first label and adds the name of the label to it. The apply, and not the
task, makes the group, because two jobs can each add a label to one image.

```
plate.zarr/A/1/0/labels/zarr.json      "labels": ["nuclei"]
```

### OME-Zarr 1.x

1.x lists every node in the same way, so the apply has one rule for every changeset. The
new node can go inside any collection of the dataset. The document of the new node must
have the id and the type that the changeset states.

The apply adds one entry to the `nodes` of the collection. The path of the entry is
relative to the folder of the collection.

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
