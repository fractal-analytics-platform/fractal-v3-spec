"""The delete for OME-Zarr 0.5: remove the nodes to delete from the dataset.

The delete runs when no job and no apply runs on the dataset, as one process.
For each node, it does two steps, in this order: list, folder. See ``docs/delete.md``. 0.5 lists each role in its
own way, and the specification has one 0.5 rule so far, for a label.
"""

import json
import shutil
from pathlib import Path

from fractal_spec.models.delete.common import DeleteResult
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord


class NoRule(Exception):
    """The delete has no rule for the role of this node."""


def delete_nodes(
    dataset: DatasetRecord, records: list[NodeRecord], nodes: list[NodeRef]
) -> DeleteResult:
    """Delete ``nodes`` from ``dataset``. ``records`` are the node records of
    the dataset before the delete."""
    doomed = [record for record in records if NodeRef(path=record.path, id=record.id) in nodes]
    doomed.sort(key=lambda record: (record.path, record.id or ""))

    removed = []
    for record in doomed:
        # One rule for each role. The list is closed.
        if record.fractal.role != "label":
            raise NoRule(f"the delete has no rule for a {record.fractal.role}")

        # 1. List. The delete removes the name of the label from the group
        #    <image>/labels. The delete writes nothing when the name already
        #    no longer exists, so the delete can run again.
        labels = Path(dataset.folder) / record.parent.path / "labels" / "zarr.json"
        group = json.loads(labels.read_text())
        if record.name in group["attributes"]["ome"]["labels"]:
            group["attributes"]["ome"]["labels"].remove(record.name)
            labels.write_text(json.dumps(group, indent=2) + "\n")

        # 2. Folder. The delete removes <image>/labels/<name>. A folder that
        #    already no longer exists needs nothing.
        shutil.rmtree(Path(dataset.folder) / record.path, ignore_errors=True)
        removed.append(NodeRef(path=record.path, id=record.id))

    return DeleteResult(removed=removed)
