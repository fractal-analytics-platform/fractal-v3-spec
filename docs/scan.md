# The scan

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`task/common.py`](../src/fractal_spec/models/task/common.py) | every version and the server | `ScanTask`, `ScanExactOutput`, `ScanMaybeOutput` | [`scan-task`](../schemas/scan-task.schema.json) |
| | | `ScanInput` | [`scan-input`](../schemas/scan-input.schema.json) |
| | | `ProbeJob` | [`probe-job`](../schemas/probe-job.schema.json) |
| [`workflow/common.py`](../src/fractal_spec/models/workflow/common.py) | every version and the server | `Scan` | [`workflow`](../schemas/workflow.schema.json) |
| [`run/common.py`](../src/fractal_spec/models/run/common.py) | every version | `ScanRequest` | [`scan-request`](../schemas/scan-request.schema.json) |
| | | `ScanResult` | [`scan-result`](../schemas/scan-result.schema.json) |
| [`changeset/common.py`](../src/fractal_spec/models/changeset/common.py) | every version | `ProbeProvenance` | |

This page is a part of the [task](task.md) [chapter](glossary.md#chapter). The [manifest](glossary.md#manifest), `Manifest`, is a shape
of the page [task package](task-package.md). The entry of `from` for a [scan](glossary.md#scan),
`ScanEntry`, is a shape of the [selection](selection.md) chapter.

## Purpose

A [user](glossary.md#user) starts with an empty [dataset](glossary.md#dataset), and the data is in another place (W1). Later the
data grows, and the user wants only the new [nodes](glossary.md#node) (WD3). A [task](glossary.md#task) takes a node and
creates nodes from it, so a task cannot start from the data in another place.

This page defines the [scan task](glossary.md#scan-task), the [scan](glossary.md#scan), the [probe](glossary.md#probe), the [list of a scan](glossary.md#list-of-a-scan), the [scan
request](glossary.md#scan-request) and the [scan result](glossary.md#scan-result). A task developer writes a scan task. The implementer of
the [server](glossary.md#server) implements the scan request, and the implementer of the [engine](glossary.md#engine) reads the
list of a scan.

## Mechanism

### The scan task

A [scan task](glossary.md#scan-task) is a [task](glossary.md#task) that looks at the outside of the [dataset](glossary.md#dataset) and says what it sees
there, as [nodes](glossary.md#node). A scan task takes no node, so it has no [node argument](glossary.md#node-argument). The [manifest](glossary.md#manifest)
holds the scan tasks in `scan_tasks`, beside `tasks`.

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
              "name": "{plate_name}", "path": "{plate_name}.zarr"},
    "well": {"promise": "maybe", "type": "collection", "role": "well"},
    "unit": {"promise": "maybe", "type": "auxiliary", "role": "unit"}
  },
  "other_outputs": false
}
```

A scan task has the [command](glossary.md#command), the [parameters](glossary.md#parameter), the [outputs](glossary.md#output), the texts and the resources
of a [task definition](glossary.md#task-definition), see [task](task.md). Three rules differ:

- An output has no `in`, because the scan task has no node argument.
- A [template](output.md) reads only a parameter that the JSON Schema requires, as a
  string or an integer.
- The `path` of an [exact output](glossary.md#exact-output) is relative to the dataset.

### The scan input and the task output

The [contract](glossary.md#contract) of a [scan task](glossary.md#scan-task) is the [command](glossary.md#command) and two [documents](glossary.md#document), as for a [task](glossary.md#task). The
[harness](glossary.md#harness) writes the [scan input](glossary.md#scan-input) in a file, and runs the command with two more arguments:
the file of the scan input, and the file where the scan task writes its [task output](glossary.md#task-output).

```json
{
  "dataset_folder": "/data/screen",
  "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
}
```

The scan task reads the OME-Zarr version in the document of the [dataset](glossary.md#dataset). The task
output is the task output of the [changeset](changeset.md) [chapter](glossary.md#chapter). Each [changeset](glossary.md#changeset)
names the [node](glossary.md#node) that the new node goes inside, in `parent`. That node is the dataset,
`{"path": "."}`, or a node of another changeset of the same task output.

```json
{
  "type": "add_node",
  "output": "plate",
  "node": {
    "type": "collection",
    "id": "5c1e0f7a-8d2b-4f6e-9a3c-1b2d3e4f5a6b",
    "name": "screen",
    "path": "screen.zarr",
    "fractal": {"role": "plate"}
  },
  "parent": {"path": "."}
}
```

```json
{
  "type": "add_value",
  "output": "unit",
  "key": "0",
  "parent": {"path": "screen.zarr/B3"},
  "fractal": {"role": "unit"},
  "value": {"files": "/raw/screen/B3_f0", "stamp": "2026-11-30T10:12:00"}
}
```

A scan task returns a changeset for each node that it sees, each time it runs. So it
also returns a node that exists, and it leaves the folder of that node as it is. A scan
task that sees nothing returns no changeset and ends with no error.

### The hash of a node of a scan

The [hash](glossary.md#hash) of a [node](glossary.md#node) of a [scan](glossary.md#scan) comes from the node itself: its type, its [role](glossary.md#role), its name,
its path and, for an [auxiliary node](glossary.md#auxiliary-node), its value. The [scan task](glossary.md#scan-task) and its [parameters](glossary.md#parameter) are
not in this hash. See [node](node.md).

A [user](glossary.md#user) who changes a parameter of a scan loses no node by this change. The scan task
returns the same wells and the same [units](glossary.md#unit), and each one has the same hash as before.
So the nodes that later [steps](glossary.md#step) created from them stay.

The [framework](glossary.md#framework) cannot see the data outside the [dataset](glossary.md#dataset). The framework sees a change of
that data only when a node of a scan changes, for example the stamp in the value of a
unit.

### The scan in the workflow

A [scan](glossary.md#scan) is one use of a [scan task](glossary.md#scan-task) in a [workflow](glossary.md#workflow). The workflow holds the scans in
`scans`, beside `steps`. A scan is three kinds of data: an id, the scan task with its
[task package](glossary.md#task-package) and the version, and the values of the [parameters](glossary.md#parameter).

```json
{
  "scans": [
    {
      "id": "convert_init",
      "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
      "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
    }
  ],
  "steps": [
    {
      "id": "convert",
      "name": "Convert the plate",
      "task": {"package": "example-tasks", "name": "convert_compute", "version": "1.0.0"},
      "parameters": {"compression": "zstd"},
      "primary": {"from": [{"scan": "convert_init", "output": "unit"}]}
    }
  ]
}
```

A scan has no [selection](glossary.md#selection), because its scan task takes no [node](glossary.md#node). An id is one scan or one
[step](glossary.md#step) of the workflow. A step takes the nodes of a scan with the entry
`{"scan": "convert_init", "output": "unit"}` in a `from`, see
[selection](selection.md).

### The probe and the scan request

A [probe](glossary.md#probe) is one execution of the [scan task](glossary.md#scan-task) of a [scan](glossary.md#scan). A scan probes only when a [user](glossary.md#user)
sends a [scan request](glossary.md#scan-request). A [run](glossary.md#run) starts no probe. So a run reads the outside of the [dataset](glossary.md#dataset)
at no time, and the same [workflow](glossary.md#workflow) on the same [nodes](glossary.md#node) gives the same run.

A scan request names the dataset and the scans that probe:

```json
{"dataset": "screen", "scans": ["convert_init"]}
```

The [server](glossary.md#server) refuses a scan request in four cases:

- another request changes the dataset, see [server](server.md),
- an id is not the id of a scan of the workflow,
- a scan names a scan task that no registered [manifest](glossary.md#manifest) has for the OME-Zarr version of
  the dataset,
- a [parameter](glossary.md#parameter) value of a scan does not follow the JSON Schema of its scan task.

The server gives the scan request an id. For each scan of the request, the server
creates one [job](glossary.md#job) and starts it through the [runner](glossary.md#runner), see [runner](runner.md). The job of a
probe names its scan, and has no [step](glossary.md#step) and no node:

```json
{
  "run": "5e0c7d1a-2b3f-4c8e-9a6d-7f1e2d3c4b5a",
  "job": "a4c1e8b2-6d7f-4e0a-8b9c-3d2e1f0a9b8c",
  "hash": "d6db314eb38272855f3910db234c58c11a7b912d7c345ff2532abb17d1c512e5",
  "scan": "convert_init",
  "ome_zarr_version": "1.0",
  "dataset_folder": "/data/screen",
  "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
  "command": "convert_init",
  "exact": ["plate"],
  "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
}
```

`run` is the id of the scan request, and `hash` is the [hash](glossary.md#hash) of the [provenance](glossary.md#provenance) of the
probe. The [harness](glossary.md#harness) writes the [scan input](glossary.md#scan-input) from this job.

The [changesets](glossary.md#changeset) of a probe go through the [apply](apply.md), as the changesets of every
job. A probe that fails changes nothing, and its [error text](glossary.md#error-text) is the error text of its
job. The server stores one [probe record](glossary.md#probe-record) for each probe, see
[records of a run](run-records.md).

### The list of a scan

Each [scan](glossary.md#scan) has a [list](glossary.md#list-of-a-scan) of [nodes](glossary.md#node). A [step](glossary.md#step) that names the scan takes its nodes from this
[list](glossary.md#list-of-a-scan). A [probe](glossary.md#probe) changes the [list](glossary.md#list-of-a-scan) in three ways:

- **A new node.** The probe returns a node that the list does not hold. The list gets
  the node.
- **The same node.** The probe returns a node with the [hash](glossary.md#hash) of a node of the list.
  Nothing changes.
- **A changed node.** The probe returns a node with the [node reference](glossary.md#node-reference) of a node of the
  list, and with another hash. The new node takes the place of the old node, and the
  [ledger entry](glossary.md#ledger-entry) of the old node gets the state `gone`.

A [user](glossary.md#user) loses what the [jobs](glossary.md#job) created from a node that changed. The old node is no longer
in the list, so the next [run](glossary.md#run) deletes each node that a job created from it. The run then
creates these nodes again from the new node.

A node of the list that the probe does not return stays in the list. Only a [delete](glossary.md#delete)
removes it. The data outside the [dataset](glossary.md#dataset) can go while the dataset still needs the
node, for example when a user moves the raw files to an archive.

The [ledger](glossary.md#ledger) stores the list, see [ledger](ledger.md). Each probe has a [job line](glossary.md#job-line), and the
[provenance](glossary.md#provenance) of a probe names its scan:

```json
{
  "scheme": 1,
  "scan": "convert_init",
  "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
  "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
}
```

The job line of a probe holds the hash of each node that the probe returned. The [list
of a scan](glossary.md#list-of-a-scan) is each node that a probe of the scan returned and that is not deleted.

### The scan result

The [server](glossary.md#server) returns one [scan result](glossary.md#scan-result) for each [probe](glossary.md#probe). The [apply](apply.md) computes the
scan result, which says what the probe changed in the [list](glossary.md#list-of-a-scan):

```json
{
  "scan": "convert_init",
  "new": [
    {"path": "screen.zarr/B4"},
    {"path": "screen.zarr/B4", "id": "unit/0"}
  ],
  "changed": [{"path": "screen.zarr/B3", "id": "unit/0"}],
  "same": 369,
  "not_seen": [{"path": "screen.zarr/H12", "id": "unit/1"}]
}
```

`new`, `changed` and `not_seen` name the [nodes](glossary.md#node) of the three groups. `same` is the
number of nodes that the probe returned with the same [hash](glossary.md#hash).

### A scan that changed

A [scan](glossary.md#scan) has probed when its last applied probe has the id, the [scan task](glossary.md#scan-task), the version
and the values of the [parameters](glossary.md#parameter) that the [workflow](glossary.md#workflow) writes. The [job line](glossary.md#job-line) of the [probe](glossary.md#probe)
holds them. The [server](glossary.md#server) refuses a [run request](glossary.md#run-request) while a scan of the workflow has not
probed. Without this rule, a [run](glossary.md#run) works on a [list](glossary.md#list-of-a-scan) that the scan
of the workflow did not make.

So a [user](glossary.md#user) sends a [scan request](glossary.md#scan-request) after each change of a scan, before the next run. A new
version of a [task package](glossary.md#task-package) changes a scan only when the user writes the new version in
the scan.

### A scan that leaves the workflow

A [user](glossary.md#user) who removes a [scan](glossary.md#scan) from the [workflow](glossary.md#workflow) loses the [nodes](glossary.md#node) of its [list](glossary.md#list-of-a-scan), and each node
that a [job](glossary.md#job) created from them. The next [run](glossary.md#run) deletes them, as it deletes the nodes of a
[step](glossary.md#step) that leaves the workflow. The [preview](glossary.md#preview) names these nodes before the run, see
[run](run.md).

The id is the identity of the [list](glossary.md#list-of-a-scan). A scan with a new id is a new scan with an empty
[list](glossary.md#list-of-a-scan). When the new scan probes and returns the same nodes, the nodes have the same
[hashes](glossary.md#hash). Then the run deletes nothing.

### A foreign output

An [output](glossary.md#output) of a [scan task](glossary.md#scan-task) can have `"foreign": true`. Then the scan task writes no data
for the [node](glossary.md#node) and returns its [changeset](glossary.md#changeset). The [apply](glossary.md#apply) checks that the data is there, and
refuses a [document](glossary.md#document) that holds another [hash](glossary.md#hash), see [apply](apply.md). An [import](glossary.md#import) uses this
mark, see [converter](converter.md).

## Examples

A test checks each example of this page against its model.

```
uv run pytest tests/test_documents.py
```

[`mock/examples/scan_05.py`](../mock/examples/scan_05.py) and
[`mock/examples/scan_1x.py`](../mock/examples/scan_1x.py) probe one [scan](glossary.md#scan) two times, in
each OME-Zarr version. The [scan task](glossary.md#scan-task) `find_units` returns one [unit](glossary.md#unit) for each file of a
folder. The second [probe](glossary.md#probe) shows a new [node](glossary.md#node), the same node, a changed node and a node
that is not seen. The mock has no node of a scan with a folder.

```
uv run python -m mock.examples.scan_05
uv run python -m mock.examples.scan_1x
```
