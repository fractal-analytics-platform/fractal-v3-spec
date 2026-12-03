from typing import override

from _models import Record, Result, Update
from _protocols import DatabaseInterface


class DatabaseStore(DatabaseInterface):
    def __init__(self, config):
        print(f"[db] Initialize database based on {config=}")
        # The two tables of this example, in memory.
        self._records: dict[int, list[Record]] = {}
        self._applied_jobs: dict[int, set[str]] = {}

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
    def write_update(self, update: Update) -> None:
        print(f"[db] write {update=}")
        # More realistic implementation:
        # with self._get_session() as session:
        #     session.insert(...)
        #     session.update(...)
        #     session.delete(...)

    @override
    def write_result(self, dataset_id: int, result: Result) -> None:
        print(f"[db] write the result of the {result.system_task}: {result.records}")
        records = self._records.setdefault(dataset_id, [])
        applied_jobs = self._applied_jobs.setdefault(dataset_id, set())
        if result.system_task == "apply":
            records.extend(result.records)
            applied_jobs.update(result.applied_jobs)
        if result.system_task == "delete":
            for record in result.records:
                records.remove(record)
