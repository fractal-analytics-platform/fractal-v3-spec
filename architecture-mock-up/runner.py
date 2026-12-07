from typing import Any, override

from _models import Job, Record, Result, Update
from _protocols import RunnerInterface, WriteHook

# The cluster of this example: the id of each job that runs on SLURM. The cluster
# outlives the server, so this list is outside the runner object.
_CLUSTER: list[int] = []


class Runner(RunnerInterface):
    def __init__(self, config: Any):
        # The runner object holds no job. A new runner finds on the cluster each
        # job that an earlier runner submitted.
        print(f"[runner] Initialize runner based on {config=}")

    @override
    def submit_job(self, job: Job) -> None:
        print(f"[runner] submit_job for {job=}")
        _CLUSTER.append(job.id)

    @override
    def wait_for_ended_jobs(self, job_ids: list[int], write_hook: WriteHook) -> None:
        # Wait until at least one of the jobs has ended, and write its update.
        # The other jobs still run. We simulate SLURM: each call ends the job
        # that runs for the longest time.
        on_cluster = [one for one in _CLUSTER if one in job_ids]
        if not on_cluster:
            # The runner cannot find the process of a job: the job failed.
            for job_id in job_ids:
                print(f"[runner] The process of the job {job_id} is gone.")
                write_hook(Update(job_id, state="failed"))
            return
        job_id = on_cluster[0]
        _CLUSTER.remove(job_id)
        print(f"[runner] Job {job_id} is complete, write its update to the db.")
        write_hook(Update(job_id, state="done"))
        print(f"[runner] {len(_CLUSTER)} jobs still run.")

    @override
    def cancel_job(self, job: Job) -> None:
        print(f"[runner] cancel_job for {job=}")
        if job.id in _CLUSTER:
            _CLUSTER.remove(job.id)

    @override
    def run_system_task(self, name: str, task_input: list) -> Result:
        # A system task is one process where the dataset is. It reads and writes
        # the dataset on disk, and returns what the application must store.
        print(f"[runner] run the system task {name} for {len(task_input)} items")
        if name != "apply":
            return Result(system_task=name, records=list(task_input), applied_jobs=[])
        # We simulate the apply: the scan saw the two nodes "A" and "B", and any
        # other job created one node.
        records = []
        for job in task_input:
            if job.hash == "scan":
                records.extend([Record("A"), Record("B")])
            else:
                records.append(Record(job.hash))
        return Result(
            system_task=name,
            records=records,
            applied_jobs=[job.hash for job in task_input],
        )
