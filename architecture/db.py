from typing import override

from common import DatabaseInterface, Record, Update


class DatabaseStore(DatabaseInterface):
    _updates: list[Update]

    def __init__(self, config):
        print(f"[db] Initialize database based on {config=}")
        self._updates = []

    @override
    def get_records(self, dataset_id: int) -> list[Record]:
        return [Record(dataset_id=dataset_id), Record(dataset_id=dataset_id)]
        # More realistic implementation:
        # with self._get_session() as session:
        #     records = session.select(dataset_id=dataset_id)
        #     return records

    @override
    def write_update(self, update: Update) -> None:
        print(f"[db] write {update=}")
        self._updates.append(update)
        # More realistic implementation:
        # with self._get_session() as session:
        #     session.insert(...)
        #     session.update(...)
        #     session.delete(...)
