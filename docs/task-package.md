# The task package

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `Manifest` | [`manifest`](../schemas/manifest.schema.json) |

This document is a part of the [task](task.md) chapter. The task definition,
`TaskDefinition`, is a shape of that chapter.

## Purpose

A task developer gives tasks to other people. The server must know each task before a
run, and the runner must start its command. A developer must be able to write a task
without a library of Fractal (T10). A Python developer wants to write only a function.

This document defines the task package, the manifest, the environment and the task
library.

## Mechanism

### The manifest

A task package holds tasks. The manifest is the one JSON document that a task package
gives about itself: its name, its version and its task definitions.

```json
{
  "package": "example-tasks",
  "version": "1.0.0",
  "tasks": [
    {
      "name": "segment",
      "command": "segment",
      "ome_zarr_version": "0.5",
      "primary": {"name": "image", "accepts": {"type": "image"}},
      "parameters": {"type": "object", "properties": {"label_name": {"type": "string"}}}
    },
    {
      "name": "segment",
      "command": "segment",
      "ome_zarr_version": "1.0",
      "primary": {"name": "image", "accepts": {"type": "multiscale"}},
      "secondary": {"container": {"accepts": {"type": "collection"}}},
      "parameters": {"type": "object", "properties": {"label_name": {"type": "string"}}}
    }
  ]
}
```

- A task that writes two OME-Zarr versions has two task definitions with the same name.
  The manifest has at most one task definition for a name and a version.
- Every task of the package has the version of the package. A step names the package,
  the task and this version, and each provenance holds the three.
- So a new version of the package is a new version of each of its tasks. A run with the
  new version deletes the nodes of the old version and makes them again.

A person registers a task package at the server, with the manifest. The server reads
the manifest as a document. The server does not import the package and runs none of its
code. The server keeps the manifest of each registered version, and the engine takes
the task definitions from it.

### The environment

The command of a task runs in an environment. The environment is what the command
needs to start, for example a Python environment or a container.

An environment exists at one place, so the manifest does not name it. The runner of a
place keeps the environment of each task package at each version, see
[runner](runner.md). The specification does not define how a person makes an
environment.

### The task library

Fractal gives a Python library for the task developer, the task library. Nothing in the
task library binds. The contract of a task is the command and the two documents, see
[task](task.md). A task in another language reads and writes the documents itself.

With the task library, a task is a Python function. The node arguments and the
parameters are in the signature of the function, and the function returns the
changesets.

```python
def segment(*, image: ResolvedNodeRef, parameters: SegmentParameters) -> list[Changeset0x]:
    ...
```

The task library does five things for the developer:

- It makes the command. The command reads the task input, calls the function, and
  writes the task output.
- It makes the task definition from the signature, with the JSON Schema of the
  parameters.
- It makes the manifest from the task definitions of the package.
- It checks the values of the parameters when the task runs (T4).
- It reads the list before the function writes at the folder of a new node, as the
  contract asks.

When the function raises an error, the command ends with an error and prints a short
text of the error last (T9). The harness gives this text as the error text of the job.

## Witness

The example of the manifest is the witness. A test checks it against the `Manifest`
model. The tasks of the mock are functions, and `mock/tasks/cli.py` takes the part of
the task library for the command.

```
uv run pytest tests/test_documents.py
```
