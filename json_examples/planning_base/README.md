# The first plan of a run

The engine returns a plan from the workflow and the records. The plan opens no file.
See [run](../../docs/run.md), "The plan and the loop".

A scan `import` returned one well and two images. No job ran before. The workflow has
two steps: `segment` creates a label from each image, and `measure` creates a table
from each image and its label.

| file | what it is | model |
| --- | --- | --- |
| [`workflow.json`](workflow.json) | the workflow: one scan and two steps | `Workflow` |
| [`node_records.json`](node_records.json) | the node records: the dataset, the well and the two images | `NodeRecord` |
| [`plan.json`](plan.json) | the plan that the engine returns | `Plan` |

The example leaves out the other data that the plan reads: the task definitions, the
dataset record, the hashes of the applied jobs, the list of the scan and the id of the
run.

The list of the scan `import` holds the well and the two images. The primary selection
of each step takes its candidates from this list.

In the plan:

- **`jobs`.** The plan holds one job of `segment` for each image. Each job holds the id
  of the run, a new id of its own, and its hash.
- **`steps`.** The two candidates of `measure` are waiting, because the jobs of
  `segment` can still create a label. The plan states their number and names none of
  them.
- **`deletes` and `clears`.** The two lists are empty, because the workflow requires
  each node of the dataset.

The loop starts the two jobs. After their apply, the loop requests the next plan, and
that plan holds the two jobs of `measure`.
