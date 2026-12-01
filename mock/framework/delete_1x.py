"""The delete for OME-Zarr 1.x: remove the nodes to delete from the dataset.

The delete runs when no job and no apply runs on the dataset, as one process.
First it reads the kept marks on disk. Then, for each node, it does two steps,
in this order: list, folder. See ``docs/delete.md``. 1.x lists every node in
the same way, so the delete has one rule for every node.
"""

import json
import posixpath
import shutil
from pathlib import Path

from fractal_spec.models.delete.common import DeleteResult, KeptNode
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord

FRACTAL_KEPT = "https://fractal.design/v3/kept"


def delete_nodes(
    dataset: DatasetRecord, records: list[NodeRecord], nodes: list[NodeRef]
) -> DeleteResult:
    """Delete ``nodes`` from ``dataset``. ``records`` are the node records of
    the dataset before the delete."""
    doomed = [record for record in records if NodeRef(path=record.path, id=record.id) in nodes]
    doomed.sort(key=lambda record: (record.path, record.id or ""))

    # 1. The kept nodes. The delete reads the document of each node to delete
    #    and of each node inside it. The node records name the nodes inside. In
    #    1.x the kept mark is one trait of the node. Here a node to delete is
    #    a Zarr group.
    kept = []
    for record in records:
        if not any(record.path == d.path or record.path.startswith(d.path + "/") for d in doomed):
            continue
        document = Path(dataset.folder) / record.path / "zarr.json"
        if not document.exists():
            continue
        traits = json.loads(document.read_text())["attributes"]["ome"].get("traits", [])
        for trait in traits:
            if trait["type"] == FRACTAL_KEPT:
                kept.append(
                    KeptNode(
                        node=NodeRef(path=record.path, id=record.id),
                        kept={"reason": trait["reason"]},
                    )
                )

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
        # 2. List. The delete removes the entry that names the node from the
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

        # 3. Folder. The delete removes the folder of the node. A folder that
        #    already no longer exists needs nothing.
        shutil.rmtree(Path(dataset.folder) / record.path, ignore_errors=True)
        removed.append(NodeRef(path=record.path, id=record.id))

    return DeleteResult(removed=removed, kept=[])
