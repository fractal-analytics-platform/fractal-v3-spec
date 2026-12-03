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

This page is a part of the [task](task.md) chapter. The manifest, `Manifest`, is a shape
of the page [task package](task-package.md). The entry of `from` for a scan,
`ScanEntry`, is a shape of the [selection](selection.md) chapter.

## Purpose

A user starts with an empty dataset, and the data is in another place (W1). Later the
data grows, and the user wants only the new nodes (WD3). A task takes a node and
creates nodes from it, so a task cannot start from the data in another place.

This page defines the scan task, the scan, the probe, the list of a scan, the scan
request and the scan result. A task developer writes a scan task. The implementer of
the server implements the scan request, and the implementer of the engine reads the
list of a scan.

## Mechanism

### The scan task

A scan task is a task that looks at the outside of the dataset and says what it sees
there, as nodes. A scan task takes no node, so it has no node argument. The manifest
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

A scan task has the command, the parameters, the outputs, the texts and the resources
of a task definition, see [task](task.md). Three rules differ:

- An output has no `in`, because the scan task has no node argument.
- A [template](output.md) reads only a parameter that the JSON Schema requires, as a
  string or an integer.
- The `path` of an exact output is relative to the dataset.

### The scan input and the task output

The contract of a scan task is the command and two documents, as for a task. The
harness writes the scan input in a file, and runs the command with two more arguments:
the file of the scan input, and the file where the scan task writes its task output.

```json
{
  "dataset": "/data/screen",
  "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
}
```

The scan task reads the OME-Zarr version in the document of the dataset. The task
output is the task output of the [changeset](changeset.md) chapter. Each changeset
names the node that the new node goes inside, in `inside`. That node is the dataset,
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
  "inside": {"path": "."}
}
```

```json
{
  "type": "add_value",
  "output": "unit",
  "key": "0",
  "inside": {"path": "screen.zarr/B3"},
  "fractal": {"role": "unit"},
  "value": {"files": "/raw/screen/B3_f0", "stamp": "2026-11-30T10:12:00"}
}
```

A scan task returns a changeset for each node that it sees, each time it runs. So it
also returns a node that exists, and it leaves the folder of that node as it is. A scan
task that sees nothing returns no changeset and ends with no error.

### The hash of a node of a scan

The hash of a node of a scan comes from the node itself: its type, its role, its name,
its path and, for an auxiliary node, its value. The scan task and its parameters are
not in this hash. See [node](node.md).

A user who changes a parameter of a scan loses no node by this change. The scan task
returns the same wells and the same units, and each one has the same hash as before.
So the nodes that later steps created from them stay.

The framework cannot see the data outside the dataset. The framework sees a change of
that data only when a node of a scan changes, for example the stamp in the value of a
unit.

### The scan in the workflow

A scan is one use of a scan task in a workflow. The workflow holds the scans in
`scans`, beside `steps`. A scan is three kinds of data: an id, the scan task with its
task package and the version, and the values of the parameters.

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

A scan has no selection, because its scan task takes no node. An id is one scan or one
step of the workflow. A step takes the nodes of a scan with the entry
`{"scan": "convert_init", "output": "unit"}` in a `from`, see
[selection](selection.md).

### The probe and the scan request

A probe is one execution of the scan task of a scan. A scan probes only when a user
sends a scan request. A run starts no probe. So a run reads the outside of the dataset
at no time, and the same workflow on the same nodes gives the same run.

A scan request names the dataset and the scans that probe:

```json
{"dataset": "screen", "scans": ["convert_init"]}
```

The server refuses a scan request in four cases:

- another request changes the dataset, see [server](server.md),
- an id is not the id of a scan of the workflow,
- a scan names a scan task that no registered manifest has for the OME-Zarr version of
  the dataset,
- a parameter value of a scan does not follow the JSON Schema of its scan task.

The server gives the scan request an id. For each scan of the request, the server
creates one job and starts it through the runner, see [runner](runner.md). The job of a
probe names its scan, and has no step and no node:

```json
{
  "run": "5e0c7d1a-2b3f-4c8e-9a6d-7f1e2d3c4b5a",
  "job": "a4c1e8b2-6d7f-4e0a-8b9c-3d2e1f0a9b8c",
  "hash": "d6db314eb38272855f3910db234c58c11a7b912d7c345ff2532abb17d1c512e5",
  "scan": "convert_init",
  "ome_zarr_version": "1.0",
  "dataset": "/data/screen",
  "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
  "command": "convert_init",
  "exact": ["plate"],
  "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
}
```

`run` is the id of the scan request, and `hash` is the hash of the provenance of the
probe. The harness writes the scan input from this job.

The changesets of a probe go through the [apply](apply.md), as the changesets of every
job. A probe that fails changes nothing, and its error text is the error text of its
job. The server stores one probe record for each probe, see
[records of a run](run-records.md).

### The list of a scan

Each scan has a list of nodes. A step that names the scan takes its nodes from this
list. A probe changes the list in three ways:

- **A new node.** The probe returns a node that the list does not hold. The list gets
  the node.
- **The same node.** The probe returns a node with the hash of a node of the list.
  Nothing changes.
- **A changed node.** The probe returns a node with the node reference of a node of the
  list, and with another hash. The new node takes the place of the old node, and the
  ledger entry of the old node gets the state `gone`.

A user loses what the jobs created from a node that changed. The old node is no longer
in the list, so the next run deletes each node that a job created from it. The run then
creates these nodes again from the new node.

A node of the list that the probe does not return stays in the list. Only a delete
removes it. The data outside the dataset can go while the dataset still needs the
node, for example when a user moves the raw files to an archive.

The ledger stores the list, see [ledger](ledger.md). Each probe has a job line, and the
provenance of a probe names its scan:

```json
{
  "scheme": 1,
  "scan": "convert_init",
  "task": {"package": "example-tasks", "name": "convert_init", "version": "1.0.0"},
  "parameters": {"raw_path": "/raw/screen", "plate_name": "screen"}
}
```

The job line of a probe holds the hash of each node that the probe returned. The list
of a scan is each node that a probe of the scan returned and that is not deleted.

### The scan result

The server returns one scan result for each probe. The [apply](apply.md) computes the
scan result, which says what the probe changed in the list:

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

`new`, `changed` and `not_seen` name the nodes of the three groups. `same` is the
number of nodes that the probe returned with the same hash.

### A scan that changed

A scan has probed when its last applied probe has the id, the scan task, the version
and the values of the parameters that the workflow writes. The job line of the probe
holds them. The server refuses a run request while a scan of the workflow has not
probed. Without this rule, a run works on a list that the scan
of the workflow did not make.

So a user sends a scan request after each change of a scan, before the next run. A new
version of a task package changes a scan only when the user writes the new version in
the scan.

### A scan that leaves the workflow

A user who removes a scan from the workflow loses the nodes of its list, and each node
that a job created from them. The next run deletes them, as it deletes the nodes of a
step that leaves the workflow. The preview names these nodes before the run, see
[run](run.md).

The id is the identity of the list. A scan with a new id is a new scan with an empty
list. When the new scan probes and returns the same nodes, the nodes have the same
hashes. Then the run deletes nothing.

### A foreign output

An output of a scan task can have `"foreign": true`. Then the scan task writes no data
for the node and returns its changeset. The apply checks that the data is there, and
refuses a document that holds another hash, see [apply](apply.md). An import uses this
mark, see [converter](converter.md).

## Witness

The examples of this page are the witness. A test checks each example against its
model.

```
uv run pytest tests/test_documents.py
```

[`mock/witnesses/scan_05.py`](../mock/witnesses/scan_05.py) and
[`mock/witnesses/scan_1x.py`](../mock/witnesses/scan_1x.py) probe one scan two times, in
each OME-Zarr version. The scan task `find_units` returns one unit for each file of a
folder. The second probe shows a new node, the same node, a changed node and a node
that is not seen. The mock has no node of a scan with a folder.

```
uv run python -m mock.witnesses.scan_05
uv run python -m mock.witnesses.scan_1x
```
