from typing import Any, override

from _models import Job, Record, Result, Update
from _protocols import RunnerInterface

# The cluster of this example: the id of each job that runs on SLURM, and the id of
# each job that left a job result. The cluster outlives the server, so the two lists
# are outside the runner object.
_CLUSTER: list[int] = []
_JOB_RESULTS: set[int] = set()


class Runner(RunnerInterface):
    def __init__(self, config: Any):
        # The runner object holds no job. A new runner finds on the cluster each
        # job that an earlier runner started, by the id of the job.
        print(f"[runner] Initialize runner based on {config=}")

    @override
    def start_jobs(self, jobs: list[Job]) -> None:
        # The runner gets the jobs as a set, so it can start them together.
        print(f"[runner] start_jobs for {jobs=}")
        _CLUSTER.extend(job.id for job in jobs)

    @override
    def state_of_jobs(self, job_ids: list[int]) -> list[Update]:
        # Return the state of each job, as it is now. We simulate SLURM: at each
        # request, the job that runs for the longest time has ended.
        on_cluster = [one for one in _CLUSTER if one in job_ids]
        if on_cluster:
            ended = on_cluster[0]
            _CLUSTER.remove(ended)
            _JOB_RESULTS.add(ended)
            print(f"[runner] Job {ended} is complete. {len(_CLUSTER)} jobs still run.")
        updates = []
        for job_id in job_ids:
            if job_id in _CLUSTER:
                updates.append(Update(job_id, state="running"))
            elif job_id in _JOB_RESULTS:
                # The same end state at each request.
                updates.append(Update(job_id, state="done"))
            else:
                # The runner cannot find the process, and the job has no job result.
                print(f"[runner] The process of the job {job_id} is gone.")
                updates.append(Update(job_id, state="failed"))
        return updates

    @override
    def cancel_jobs(self, job_ids: list[int]) -> None:
        print(f"[runner] cancel_jobs for {job_ids=}")
        for job_id in job_ids:
            if job_id in _CLUSTER:
                _CLUSTER.remove(job_id)

    @override
    def run_system_task(self, name: str, dataset_id: int, task_input: list) -> Result:
        # A system task is one process where the dataset is. It reads and writes
        # the dataset on disk, and returns what the application must store. A real
        # runner starts it only after each earlier system task of the dataset has
        # ended.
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
