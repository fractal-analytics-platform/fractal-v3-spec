# The job records and the ledger during a run

The job record states what a job does now. The ledger states which jobs are applied.
Only the apply writes the ledger for a job, so the ledger changes only after a job has
ended with a job result. See [ledger](../../docs/ledger.md) and
[records of a run](../../docs/run-records.md).

The example is the run of [`planning_base`](../planning_base/README.md): two jobs of
`segment`, one for each image. The job of `A1/0.zarr` ends with a job result. The job
of `A1/1.zarr` fails.

| moment | the job records | the ledger |
| --- | --- | --- |
| 1. The loop added the two jobs. | [`1_job_records.json`](1_job_records.json): the two jobs are `submitted` | [`1_ledger.json`](1_ledger.json): the lines of the probe only |
| 2. The first job has ended, and its apply has ended. The second job runs. | [`2_job_records.json`](2_job_records.json): `done` and applied, and `running` | [`2_ledger.json`](2_ledger.json): two new lines, the node line of the label and the job line of the job |
| 3. The second job has failed. | [`3_job_records.json`](3_job_records.json): `done` and applied, and `failed` with its error text | the same as at moment 2 |

Each file of job records is a list of `JobRecord`. Each file of the ledger is a list of
`LedgerLine`.

- **The ledger before the run.** The ledger is not empty, because the probe of the scan
  `import` was applied. The ledger holds the node line of the well and of each image,
  and then the job line of the probe.
- **The order of the lines.** The apply writes the node line of the label first, and the
  job line of the job last.
- **The failed job.** A failed job is not applied, so the ledger gets no line for it.
  The job record is the only record of the failed job.

The example differs from the real data in two points. The file `fractal/ledger.jsonl`
holds each ledger line on one line of text, and is not a JSON list. A job record that
is not applied also holds `to_apply`, the entry of the apply input for the job.
