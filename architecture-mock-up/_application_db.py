from typing import override

from _models import Job, JobRecord, Record, Result, RunRecord, Update
from _protocols import DatabaseInterface


class DatabaseStore(DatabaseInterface):
    def __init__(self, config):
        print(f"[db] Initialize database based on {config=}")
        # The four tables of this example, in memory.
        self._records: dict[int, list[Record]] = {}
        self._applied_jobs: dict[int, set[str]] = {}
        self._run_records: dict[int, RunRecord] = {}  # By the id of the run.
        self._job_records: dict[int, JobRecord] = {}  # By the id of the job.

    def start_run(self, dataset_id: int) -> int:
        # Only the server calls this. In this example the active run record is the
        # only lock of the dataset: the server refuses a run while a run is active.
        for run_record in self._run_records.values():
            if run_record.dataset_id == dataset_id and run_record.state == "active":
                raise RuntimeError(f"The run {run_record.id} is active for this dataset.")
        run_id = len(self._run_records) + 1
        self._run_records[run_id] = RunRecord(run_id, dataset_id, state="active")
        print(f"[db] start the run {run_id}")
        return run_id

    def get_active_run(self, dataset_id: int) -> int | None:
        for run_record in self._run_records.values():
            if run_record.dataset_id == dataset_id and run_record.state == "active":
                return run_record.id
        return None

    @override
    def end_run(self, run_id: int, state: str) -> None:
        print(f"[db] end the run {run_id} as {state}")
        old = self._run_records[run_id]
        self._run_records[run_id] = RunRecord(old.id, old.dataset_id, state)

    @override
    def get_records(self, dataset_id: int) -> list[Record]:
        return list(self._records.get(dataset_id, []))
        # More realistic implementation:
        # with self._get_session() as session:
        #     records = session.select(dataset_id=dataset_id)
        #     return records

    @override
    def get_applied_jobs(self, dataset_id: int) -> set[str]:
        return set(self._applied_jobs.get(dataset_id, set()))

    @override
    def get_job_records(self, run_id: int) -> list[JobRecord]:
        return [record for record in self._job_records.values() if record.run_id == run_id]

    @override
    def get_waiting_job_records(self, dataset_id: int) -> list[JobRecord]:
        # The job records of every run of the dataset whose job result waits for
        # its apply: the job is done, and no apply read its job result.
        return [
            record
            for record in self._job_records.values()
            if self._run_records[record.run_id].dataset_id == dataset_id
            and record.state == "done"
            and not record.applied
        ]

    @override
    def add_job_records(self, jobs: list[Job]) -> None:
        print(f"[db] add the job records of {[job.hash for job in jobs]}")
        for job in jobs:
            self._job_records[job.id] = JobRecord(job.run_id, job.id, job.hash, state="submitted")

    @override
    def write_updates(self, updates: list[Update]) -> None:
        for update in updates:
            # The job of a scan has no job record in this example.
            old = self._job_records.get(update.job_id)
            # Write an update only when its state differs from the state of the record.
            # In `docs/runner.md` the loop does this test. Here the database does it,
            # so that the loop and the server of this example share one line.
            if old is None or old.state == update.state:
                continue
            print(f"[db] write {update=}")
            self._job_records[update.job_id] = JobRecord(
                old.run_id, old.job_id, old.hash, update.state, old.applied
            )
        # More realistic implementation:
        # with self._get_session() as session:
        #     session.insert(...)
        #     session.update(...)
        #     session.delete(...)

    @override
    def end_apply(self, dataset_id: int, result: Result, job_ids: list[int]) -> None:
        print(f"[db] write the result of the {result.system_task}: {result.records}")
        self._records.setdefault(dataset_id, []).extend(result.records)
        self._applied_jobs.setdefault(dataset_id, set()).update(result.applied_jobs)
        # The same write marks the job record of each job that the loop passed to
        # the apply, also a job that the result does not name. So no job result
        # waits after its apply. The job of a scan has no job record in this example.
        for job_id in job_ids:
            old = self._job_records.get(job_id)
            if old is not None:
                self._job_records[job_id] = JobRecord(
                    old.run_id, old.job_id, old.hash, old.state, applied=True
                )

    @override
    def end_delete(self, dataset_id: int, run_id: int, result: Result) -> None:
        # A real write also removes the stored delete, and adds the number of
        # removed nodes to the run record.
        print(f"[db] write the result of the {result.system_task}: {result.records}")
        records = self._records.setdefault(dataset_id, [])
        for record in result.records:
            records.remove(record)

    @override
    def end_clear(self, dataset_id: int, result: Result) -> None:
        # In this example no plan holds a clear, and this write does nothing.
        print(f"[db] write the result of the {result.system_task}: {result.records}")
