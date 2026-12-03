# The converter

This page is a part of the [task](task.md) chapter. The task definition is a shape of
that chapter, and its outputs are on the page [output](output.md). The run request,
`RunRequest`, is a shape of the [server](server.md) chapter.

## Purpose

A user starts with an empty dataset, and the data is in another place (W1). A task
developer writes tasks that create a whole tree of nodes from that data (T3). Later the
data grows, and the user wants only the new nodes (WD3).

This page defines the converter, the unit and the import. A task developer uses this
page to write a converter.

## Mechanism

### The converter

A converter is two tasks that create nodes from data outside the dataset.

- The first task looks at the data and says what to convert. It runs one job, on the
  dataset.
- The second task converts. It runs one job for each image.

A workflow uses the two tasks as two steps. So the images are converted in parallel, a
failed image runs again alone, and data that grows converts only the new images.

### The first task

The first task creates the collections, for example a plate and its wells. For each
image to convert, the first task creates a unit. A unit is an auxiliary node with the
role `unit`: a small JSON value that says what one job of the second task converts.

```json
{
  "name": "convert_init",
  "command": "convert_init",
  "ome_zarr_version": "1.0",
  "primary": {"name": "dataset", "accepts": {"type": "collection"}, "writable": true},
  "parameters": {"type": "object", "required": ["raw_path", "plate_name"],
                 "properties": {"raw_path": {"type": "string"},
                                "plate_name": {"type": "string"}}},
  "outputs": {
    "plate": {"promise": "exact", "type": "collection", "role": "plate",
              "in": "dataset", "hash_from": "node",
              "name": "{plate_name}", "path": "{plate_name}"},
    "well": {"promise": "maybe", "type": "collection", "role": "well",
             "in": "dataset", "hash_from": "node"},
    "unit": {"promise": "maybe", "type": "auxiliary", "role": "unit",
             "in": "dataset", "hash_from": "node"}
  },
  "other_outputs": false
}
```

The task returns each unit in a changeset of the type `add_value`, inside its well:

```json
{
  "type": "add_value",
  "output": "unit",
  "key": "0",
  "inside": {"path": "plate/B3"},
  "value": {"files": "/raw/scan1/B3_f0", "stamp": "2026-11-30T10:12:00"}
}
```

The task developer chooses what the value holds. The framework cannot see the data
outside the dataset. The framework sees a change of that data only when the value of a
unit changes, for example the stamp of a raw file.

Every output of the first task has `"hash_from": "node"`. So the hash of a well comes
from its type, its role, its name and its path, and the hash of a unit also from its
value. The parameters of the first task are not in these hashes. See [node](node.md).

Without this mark, a new value of a parameter of the first task converts every image
again. Each well gets a new hash, the job of the second task holds the hash of its
well, and so each image gets a new job.

### The second task

The second task has a unit as its primary node, and writes one image. The well of the
image is the parent of the unit.

```json
{
  "name": "convert_compute",
  "command": "convert_compute",
  "ome_zarr_version": "1.0",
  "primary": {"name": "unit", "accepts": {"type": "auxiliary", "role": "unit"}},
  "secondary": {
    "well": {"accepts": {"type": "collection", "role": "well"}, "writable": true,
             "default": {"parent_of": "unit"}}
  },
  "parameters": {"type": "object",
                 "properties": {"compression": {"type": "string"}}},
  "outputs": {
    "image": {"promise": "exact", "type": "multiscale", "role": "image",
              "in": "well", "name": "{unit.name}", "path": "{unit.name}.zarr"}
  },
  "other_outputs": false
}
```

The name of an auxiliary node is its key. So the unit with the key `0` in the well
`plate/B3` gives the image `plate/B3/0.zarr`. The task reads the value of the unit in
its task input.

### A converter that runs again

The data can grow after the converter ran, for example with new wells. The job of the
first task has the same provenance as before. So no run creates the job again.

A run request can name the step of the first task in `again`. For a named step, the
engine creates the job again.

```json
{"dataset": "screen", "again": ["convert_init"]}
```

The first task looks at the data again and returns a changeset for each collection and
each unit, as the first time. The task leaves the folder of a collection that exists as
it is. Then three cases exist for a unit:

- **The unit has the hash of a unit that exists.** It is the same unit. Its image
  exists, and no job runs for it.
- **The unit is new.** The second task has a new job, and the later steps work on the
  new image.
- **The value of a unit changed.** The run converts the image again. The unit has a new
  hash, so the image and each node that a job created from it get new jobs.

A new value of a parameter of the second task, or a new version of its task package,
converts every image again. The job of each image has a new provenance, see
[run](run.md).

### A unit with a large value

The value of an auxiliary node has at most 16 KiB. A unit can need more, for example
the paths of thousands of raw files. Then the first task writes the list in a JSON
file outside the dataset. The value of the unit holds the path of the file and a hash
of its content. A changed file gives a new hash of the unit.

### The import

An import brings OME-Zarr data that another program wrote into the dataset. The data
lies in the folder of the dataset, and Fractal moves no data.

An import has the same two tasks. The first task finds the nodes and returns one unit
for each. The output of the second task has `"foreign": true`: the task writes no data,
and the apply checks that the data is there.

```json
{
  "promise": "exact",
  "type": "multiscale",
  "role": "image",
  "in": "well",
  "foreign": true,
  "name": "{unit.name}",
  "path": "{unit.name}.zarr"
}
```

A node that a person makes by hand has the same mark, in one task with one exact
output. The job of that task fails until the data is there. See [output](output.md).

## Witness

The examples of this page are the witness. A test checks each example against its
model.

```
uv run pytest tests/test_documents.py
```
