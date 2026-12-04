# The task package

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `Manifest` | [`manifest`](../schemas/manifest.schema.json) |

This page is a part of the [task](task.md) [chapter](glossary.md#chapter). The [task definition](glossary.md#task-definition),
`TaskDefinition`, is a shape of that chapter.

## Purpose

A [task](glossary.md#task) developer provides tasks to other people. The [server](glossary.md#server) must know each task before a
[run](glossary.md#run), and the [runner](glossary.md#runner) must start its [command](glossary.md#command). A developer must be able to write a task
without a library of Fractal (T10). A Python developer wants to write only a function.

This page defines the [task package](glossary.md#task-package), the [manifest](glossary.md#manifest), the [environment](glossary.md#environment) and the [task
library](glossary.md#task-library). A task developer writes the manifest. The implementer of the server reads the
manifest, and the implementer of a runner stores the environment.

## Mechanism

### The manifest

A [task package](glossary.md#task-package) holds [tasks](glossary.md#task). The [manifest](glossary.md#manifest) is the one JSON [document](glossary.md#document) that a task package
provides about itself: its name, its version, its [task definitions](glossary.md#task-definition) and its [scan tasks](glossary.md#scan-task).

```json
{
  "package": "example-tasks",
  "version": "1.0.0",
  "tasks": [
    {
      "name": "segment",
      "command": "segment",
      "ome_zarr_version": "0.5",
      "primary": {"name": "image", "accepts": {"type": "image", "role": "image"},
                  "writable": true},
      "parameters": {"type": "object", "required": ["label_name"],
                     "properties": {"label_name": {"type": "string"}}},
      "outputs": {
        "label": {"promise": "exact", "type": "label", "role": "label", "in": "image",
                  "name": "{label_name}", "path": "labels/{label_name}"}
      },
      "other_outputs": false
    },
    {
      "name": "segment",
      "command": "segment",
      "ome_zarr_version": "1.0",
      "primary": {"name": "image", "accepts": {"type": "multiscale", "role": "image"}},
      "secondary": {
        "container": {"accepts": {"type": "collection"}, "writable": true,
                      "default": {"parent_of": "image"}}
      },
      "parameters": {"type": "object", "required": ["label_name"],
                     "properties": {"label_name": {"type": "string"}}},
      "outputs": {
        "label": {"promise": "exact", "type": "multiscale", "role": "label",
                  "in": "container",
                  "name": "{image.name}_{label_name}",
                  "path": "{image.name}_{label_name}.zarr"}
      },
      "other_outputs": false
    }
  ],
  "scan_tasks": [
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
  ]
}
```

- A task that writes two OME-Zarr versions has two task definitions with the same name.
  The manifest has at most one task definition for a name and a version.
- The two task definitions of `segment` differ. In 0.5 the label goes inside its image,
  so the [primary node argument](glossary.md#primary-node-argument) is [writable](glossary.md#writable). In [1.x](glossary.md#1x) the label goes inside a [collection](glossary.md#collection),
  and the [default node](glossary.md#default-node) of `container` is the [parent](glossary.md#parent) of the image.
- Every task of the package has the version of the package. A [step](glossary.md#step) names the package,
  the task and this version, and each [provenance](glossary.md#provenance) holds the three.
- `scan_tasks` holds the scan tasks of the package, see [scan](scan.md). A scan task
  has one definition for each OME-Zarr version, and the version of the package.
- A name is a task or a scan task of the package, and not the two.

A new version of the package deletes [nodes](glossary.md#node). A new version of the package is a new
version of each of its tasks. So a [run](glossary.md#run) with the new version deletes the nodes that the
old version created, and creates them again. The nodes of a [scan](glossary.md#scan) stay, because the [hash](glossary.md#hash)
of a node of a scan does not hold the version.

A [user](glossary.md#user) registers a task package at the [server](glossary.md#server), with the manifest. The server reads
the manifest as a document. The server does not import the package and runs none of its
code. The server stores the manifest of each registered version, and the [engine](glossary.md#engine) takes
the task definitions from the manifest. The name and the version of a package must name
one manifest, and one [environment](glossary.md#environment) at each [place](glossary.md#place). The specification does not define how a server and a
[runner](glossary.md#runner) keep their versions.

### The environment

The [command](glossary.md#command) of a [task](glossary.md#task) runs in an [environment](glossary.md#environment). The environment is what the command
needs to start, for example a Python environment or a container.

An environment exists at one [place](glossary.md#place), so the [manifest](glossary.md#manifest) does not name the environment. The
[runner](glossary.md#runner) of a place stores the environment of each [task package](glossary.md#task-package) at each version, see
[runner](runner.md). The specification does not define how a [user](glossary.md#user) creates an
environment.

### The task library

Fractal provides a Python library for the [task](glossary.md#task) developer, the [task library](glossary.md#task-library). Nothing in
the task library binds. The [contract](glossary.md#contract) of a task is the [command](glossary.md#command) and the two [documents](glossary.md#document), see
[task](task.md). A task in another language reads and writes the documents itself.

With the task library, a task is a Python function. The [node arguments](glossary.md#node-argument) and the
[parameters](glossary.md#parameter) are in the signature of the function, and the function returns the
[changesets](glossary.md#changeset).

```python
def segment(*, image: ResolvedNodeRef, parameters: SegmentParameters) -> list[AddNode0x]:
    ...
```

The task library does six actions for the developer:

- The task library creates the command. The command reads the [task input](glossary.md#task-input), calls the
  function, and writes the [task output](glossary.md#task-output).
- The task library creates the [task definition](glossary.md#task-definition) from the signature, with the JSON Schema
  of the parameters.
- The task library writes the [outputs](glossary.md#output) that the developer declares for the function in
  the task definition. See [output](output.md).
- The task library creates the [manifest](glossary.md#manifest) from the task definitions of the package.
- The task library checks the values of the parameters when the task runs (T4).
- The task library reads the [list](glossary.md#list) before the function writes at the folder of a new
  [node](glossary.md#node), as the contract requires.

When the function raises an error, the command ends with an error and prints a short
text of the error last (T9). The [harness](glossary.md#harness) returns this text as the [error text](glossary.md#error-text) of the [job](glossary.md#job).

## Examples

A test checks the example of the [manifest](glossary.md#manifest) against the `Manifest` model. The [tasks](glossary.md#task) of
the mock are functions, and `mock/tasks/cli.py` takes the part of the [task library](glossary.md#task-library) for
the [command](glossary.md#command).

```
uv run pytest tests/test_documents.py
```
