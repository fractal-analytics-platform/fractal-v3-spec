# The plan after a new parameter

A user changes a parameter of a step. The plan deletes each node that is no longer
current, and holds the jobs that create the nodes again. See [run](../../docs/run.md),
"The current node".

The example starts at the end of the run of [`planning_base`](../planning_base/README.md).
The dataset holds a label and a table for each image. Then the user changes `threshold`
of `segment` from `0.5` to `0.3`.

| file | what it is | model |
| --- | --- | --- |
| [`workflow.json`](workflow.json) | the workflow, with the new value of `threshold` | `Workflow` |
| [`node_records.json`](node_records.json) | the node records: the dataset, the well, the two images, the two labels and the two tables | `NodeRecord` |
| [`plan.json`](plan.json) | the plan that the engine returns | `Plan` |
| [`applied_jobs.json`](applied_jobs.json) | the hash of each applied job: the four jobs of the first run | |

The server reads the hashes of the applied jobs from the job lines that it stores, and
not from the node records. A job that created no node has only its job line.

The example leaves out the other data that the plan reads, as `planning_base` does.

In the plan:

- **`deletes`.** The user loses the two labels and the two tables. A parameter is in the
  hash of a job, so the workflow requires no job with the hash of the old labels. The
  plan deletes each table too, because `measure` created the table from a label.
- **`jobs`.** The plan holds one job of `segment` for each image, with the new value and
  a new hash.
- **`steps`.** The two candidates of `measure` are waiting, as in `planning_base`.

The loop starts the delete first. Then the loop requests the next plan and starts the
two jobs from that plan.
