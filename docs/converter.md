# The converter

This page is a part of the [task](task.md) [chapter](glossary.md#chapter). The [task definition](glossary.md#task-definition) is a shape of
that chapter, and its [outputs](glossary.md#output) are on the page [output](output.md). The [scan task](glossary.md#scan-task), the
[scan](glossary.md#scan) and the [scan request](glossary.md#scan-request) are shapes of the page [scan](scan.md).

## Purpose

A [user](glossary.md#user) starts with an empty [dataset](glossary.md#dataset), and the data is in another place (W1). A [task](glossary.md#task)
developer writes tasks that create a whole tree of [nodes](glossary.md#node) from that data (T3). Later the
data grows, and the user wants only the new nodes (WD3).

This page defines the [converter](glossary.md#converter), the [unit](glossary.md#unit) and the [import](glossary.md#import). A task developer uses this
page to write a converter.

## Mechanism

### The converter

A [converter](glossary.md#converter) is a [scan](glossary.md#scan) and a [step](glossary.md#step) that create [nodes](glossary.md#node) from data outside the [dataset](glossary.md#dataset).

- The scan looks at the data and says what to convert. Its [probe](glossary.md#probe) is one [job](glossary.md#job).
- The step converts. It runs one job for each image.

So the images are converted in parallel, a failed image runs again alone, and data that
grows converts only the new images.

A converter is a normal scan and a normal step. The step names the scan in its primary
[selection](glossary.md#selection), and no other rule joins the two.

### The scan task

The [scan task](glossary.md#scan-task) creates the [collections](glossary.md#collection), for example a plate and its wells. For each
image to convert, the scan task returns a [unit](glossary.md#unit). A unit is an [auxiliary node](glossary.md#auxiliary-node) with the
[role](glossary.md#role) `unit`: a small JSON value that says what one [job](glossary.md#job) of the [step](glossary.md#step) converts.

```json
{
  "name": "convert_init",
  "command": "convert_init",
  "ome_zarr_version": "1.0",
  "parameters": {"type": "object", "required": ["raw_path", "plate_name"],
                 "properties": {"raw_path": {"type": "string"},
                                "plate_name": {"type": "string"}}},
  "outputs": {
    "plate": {"promise": "exact", "type": "collection", "role": "plate",
              "name": "{plate_name}", "path": "{plate_name}"},
    "well": {"promise": "maybe", "type": "collection", "role": "well"},
    "unit": {"promise": "maybe", "type": "auxiliary", "role": "unit"}
  },
  "other_outputs": false
}
```

The scan task returns each unit in a [changeset](glossary.md#changeset) of the type `add_value`, inside its well:

```json
{
  "type": "add_value",
  "output": "unit",
  "key": "0",
  "parent": {"path": "plate/B3"},
  "value": {"files": "/raw/scan1/B3_f0", "stamp": "2026-11-30T10:12:00"}
}
```

The [task](glossary.md#task) developer chooses what the value holds. The [framework](glossary.md#framework) cannot see the data
outside the [dataset](glossary.md#dataset). The framework sees a change of that data only when the value of a
unit changes, for example the stamp of a raw file.

The [hash](glossary.md#hash) of a well comes from its type, its role, its name and its path, and the hash
of a unit also from its value. The [parameters](glossary.md#parameter) of the [scan](glossary.md#scan) are not in these hashes, see
[scan](scan.md). So a new value of a parameter of the scan that gives the same units
converts no image again.

### The task of the step

The [task](glossary.md#task) of the [step](glossary.md#step) has a [unit](glossary.md#unit) as its primary [node](glossary.md#node), and writes one image. The well of
the image is the [parent](glossary.md#parent) of the unit.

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

The name of an [auxiliary node](glossary.md#auxiliary-node) is its key. So the unit with the key `0` in the well
`plate/B3` gives the image `plate/B3/0.zarr`. The task reads the value of the unit in
its [task input](glossary.md#task-input).

The primary [selection](glossary.md#selection) of the step takes the units of the [scan](glossary.md#scan):

```json
{"from": [{"scan": "convert_init", "output": "unit"}]}
```

### Data that grows

The data can grow after the [converter](glossary.md#converter) ran, for example with new wells. A [run](glossary.md#run) does not
look at the data. The [user](glossary.md#user) sends a [scan request](glossary.md#scan-request), and then starts a run.

```json
{"dataset": "screen", "scans": ["convert_init"]}
```

The [scan task](glossary.md#scan-task) looks at the data again and returns a [changeset](glossary.md#changeset) for each [collection](glossary.md#collection) and
each [unit](glossary.md#unit), as the first time. Then three cases exist for a unit:

- **The unit has the hash of a unit that exists.** It is the same unit. Its image
  exists, and no [job](glossary.md#job) runs for it.
- **The unit is new.** The [step](glossary.md#step) has a new job, and the later steps work on the new
  image.
- **The value of a unit changed.** The run converts the image again. The unit has a new
  [hash](glossary.md#hash), so the image and each [node](glossary.md#node) that a job created from it get new jobs.

A unit that the scan task no longer returns stays, with its image. See
[scan](scan.md) for the [list of a scan](glossary.md#list-of-a-scan).

A new value of a [parameter](glossary.md#parameter) of the step, or a new version of its [task package](glossary.md#task-package), converts
every image again. The job of each image has a new [provenance](glossary.md#provenance), see [run](run.md).

### A unit with a large value

The value of an [auxiliary node](glossary.md#auxiliary-node) has at most 16 KiB. A [unit](glossary.md#unit) can need more, for example
the paths of thousands of raw files. Then the [scan task](glossary.md#scan-task) writes the list in a JSON
file outside the [dataset](glossary.md#dataset). The value of the unit holds the path of the file and a [hash](glossary.md#hash)
of its content. A changed file gives a new hash of the unit.

### The import

An [import](glossary.md#import) brings OME-Zarr data that another program wrote into the [dataset](glossary.md#dataset). The data
lies in the folder of the dataset, and Fractal moves no data.

An import is one [scan](glossary.md#scan), with no [step](glossary.md#step). Each [output](glossary.md#output) of its [scan task](glossary.md#scan-task) has
`"foreign": true`: the scan task writes no data, and returns one [changeset](glossary.md#changeset) for each
[node](glossary.md#node) that it finds. The [apply](glossary.md#apply) checks that the data of each node is there.

```json
{
  "name": "import_plate",
  "command": "import_plate",
  "ome_zarr_version": "1.0",
  "parameters": {"type": "object", "required": ["plate_path"],
                 "properties": {"plate_path": {"type": "string"}}},
  "outputs": {
    "plate": {"promise": "exact", "type": "collection", "role": "plate",
              "foreign": true, "name": "{plate_path}", "path": "{plate_path}"},
    "well": {"promise": "maybe", "type": "collection", "role": "well",
             "foreign": true},
    "image": {"promise": "maybe", "type": "multiscale", "role": "image",
              "foreign": true}
  },
  "other_outputs": false
}
```

A later step takes the images with the entry `{"scan": "import", "output": "image"}`.

The [framework](glossary.md#framework) does not see a change of an image of an import. The [hash](glossary.md#hash) of the image
comes from its type, its [role](glossary.md#role), its name and its path, and a changed image has the same
four. A developer who needs the change to show writes a [converter](glossary.md#converter): the scan task
returns a [unit](glossary.md#unit) with a stamp, and the output of the step has `"foreign": true`.

A node that a person makes by hand has the same mark, in one [task](glossary.md#task) with one [exact
output](glossary.md#exact-output). The [job](glossary.md#job) of that task fails until the data is there. See [output](output.md).

## Examples

A test checks each example of this page against its model.

```
uv run pytest tests/test_documents.py
```
