# The task output of a scan task

A scan task looks at the outside of the dataset and returns what it sees there, as
changesets. See [scan](../../docs/scan.md), "The scan input and the task output".

The example is one probe of the scan task `convert_init`, the first half of a
converter. The folder `/raw/scan1` holds two raw files of the well `A1`.

| file | what it is | model |
| --- | --- | --- |
| [`scan_input.json`](scan_input.json) | the scan input: the folder of the dataset and the values of the parameters | `ScanInput` |
| [`task_output.json`](task_output.json) | the task output: one changeset for each node that the scan task sees | `TaskOutput1x` |

In the task output:

- **The plate and the well.** Each one is an `add_node`, because the scan task wrote
  its folder. `parent` names the node that the new node goes inside: the dataset for
  the plate, and the plate for the well.
- **The two units.** Each one is an `add_value`: an auxiliary node with a value and no
  folder. The value is free. Here the value holds the raw file, its stamp and what the
  second half of the converter needs.
- **The key.** The `key` names a unit in its well. The node reference of the first unit
  is the path `plate/A1` and the id `unit/0`.

The step `convert` then takes each unit as its primary node, and creates one image
from it.
