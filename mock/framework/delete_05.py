"""The delete for OME-Zarr 0.5: remove the nodes to delete from the dataset.

The delete runs when no job and no apply runs on the dataset, as one process.
First it reads the kept marks on disk. Then, for each node, it does two steps,
in this order: list, folder. See ``docs/delete.md``. 0.5 lists each role in its
own way, and the specification has one 0.5 rule so far, for a label.
"""

import json
import shutil
from pathlib import Path

from fractal_spec.models.delete.common import DeleteResult, KeptNode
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

    # 1. The kept nodes. The delete reads the document of each node to delete
    #    and of each node inside it. The node records name the nodes inside. In
    #    0.5 the kept mark is the key ``kept`` of the Fractal block.
    kept = []
    for record in records:
        if not any(record.path == d.path or record.path.startswith(d.path + "/") for d in doomed):
            continue
        document = Path(dataset.folder) / record.path / "zarr.json"
        if not document.exists():
            continue
        block = json.loads(document.read_text())["attributes"].get("fractal", {})
        if block.get("kept"):
            kept.append(KeptNode(node=NodeRef(path=record.path, id=record.id), kept=block["kept"]))

    #    When the delete finds a kept mark, it removes none of these nodes. The
    #    delete result still names each node that already no longer exists,
    #    from a delete that stopped.
    if kept:
        gone = [
            NodeRef(path=record.path, id=record.id)
            for record in doomed
            if not (Path(dataset.folder) / record.path).exists()
        ]
        return DeleteResult(removed=gone, kept=kept)

    removed = []
    for record in doomed:
        # One rule for each role. The list is closed.
        if record.fractal.role != "label":
            raise NoRule(f"the delete has no rule for a {record.fractal.role}")

        # 2. List. The delete removes the name of the label from the group
        #    <image>/labels. The delete writes nothing when the name already
        #    no longer exists, so the delete can run again.
        labels = Path(dataset.folder) / record.parent.path / "labels" / "zarr.json"
        group = json.loads(labels.read_text())
        if record.name in group["attributes"]["ome"]["labels"]:
            group["attributes"]["ome"]["labels"].remove(record.name)
            labels.write_text(json.dumps(group, indent=2) + "\n")

        # 3. Folder. The delete removes <image>/labels/<name>. A folder that
        #    already no longer exists needs nothing.
        shutil.rmtree(Path(dataset.folder) / record.path, ignore_errors=True)
        removed.append(NodeRef(path=record.path, id=record.id))

    return DeleteResult(removed=removed, kept=[])
