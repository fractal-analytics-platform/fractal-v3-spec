"""The delete for OME-Zarr 1.x: remove the nodes to delete from the dataset.

The delete runs when no job and no apply runs on the dataset, as one process.
For each node, it does two steps, in this order: list, folder. See ``docs/delete.md``. 1.x lists every node in
the same way, so the delete has one rule for every node.
"""

import json
import posixpath
import shutil
from pathlib import Path

from fractal_spec.models.delete.common import DeleteResult
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord


def delete_nodes(
    dataset: DatasetRecord, records: list[NodeRecord], nodes: list[NodeRef]
) -> DeleteResult:
    """Delete ``nodes`` from ``dataset``. ``records`` are the node records of
    the dataset before the delete."""
    doomed = [record for record in records if NodeRef(path=record.path, id=record.id) in nodes]
    doomed.sort(key=lambda record: (record.path, record.id or ""))

    removed = []
    for record in doomed:
        # 1. List. The delete removes the entry that names the node from the
        #    ``nodes`` of the collection that holds it. The path of an entry is
        #    relative to the folder of the collection. The delete writes
        #    nothing when the entry already no longer exists, so the delete
        #    can run again.
        collection = Path(dataset.folder) / record.parent.path / "collection.json"
        href = posixpath.relpath(record.path, record.parent.path)
        listing = json.loads(collection.read_text())
        entries = [entry for entry in listing["ome"]["nodes"] if entry["path"]["href"] != href]
        if len(entries) != len(listing["ome"]["nodes"]):
            listing["ome"]["nodes"] = entries
            collection.write_text(json.dumps(listing, indent=2) + "\n")

        # 2. Folder. The delete removes the folder of the node. A folder that
        #    already no longer exists needs nothing.
        shutil.rmtree(Path(dataset.folder) / record.path, ignore_errors=True)
        removed.append(NodeRef(path=record.path, id=record.id))

    return DeleteResult(removed=removed)
