"""The witness of the delete chapter, for OME-Zarr 1.x.

The dataset of the apply witness has one label with a node record. The delete
receives that label as the node to delete, three times:

- A user wrote a kept mark directly in the document of the label, without
  Fractal. The delete finds the kept mark and removes nothing.
- The user removed the kept mark. The delete removes the label from its list
  and removes its folder.
- The delete runs again with the same node to delete. The disk does not change.

See ``docs/delete.md``.

    uv run python -m mock.witnesses.delete_1x
"""

import json
import shutil
from pathlib import Path

from fractal_spec.models.delete.common import DeleteResult
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from mock.framework.delete_1x import delete_nodes
from mock.witnesses import apply_1x

OUT = Path(__file__).parent / "out" / "delete_1x"


def run(root: str) -> tuple[DatasetRecord, NodeRecord, list[DeleteResult]]:
    """Write the dataset of the apply witness in ``<root>/dataset``, then
    delete its label three times. Return the dataset record, the node record
    of the label, and the three delete results."""
    dataset, records, applied = apply_1x.run(root)
    (label,) = applied.records
    records = [*records, label]
    nodes = [NodeRef(path=label.path, id=label.id)]
    file = Path(dataset.folder) / label.path / "zarr.json"

    # 1. A user writes a kept mark directly in the document of the label,
    #    without Fractal. The node record does not have the kept mark. The
    #    delete finds it on disk and removes nothing.
    document = json.loads(file.read_text())
    document["attributes"]["ome"]["traits"].append(
        {"type": "https://fractal.example.org/v3/kept", "reason": "corrected by hand"}
    )
    file.write_text(json.dumps(document, indent=2) + "\n")
    first = delete_nodes(dataset, records, nodes)
    print(f"kept: {[(kept.node.path, kept.kept.reason) for kept in first.kept]}")
    print(f"removed: {[node.path for node in first.removed]}")

    # 2. The user removes the kept mark. The delete removes the label.
    document = json.loads(file.read_text())
    document["attributes"]["ome"]["traits"].pop()
    file.write_text(json.dumps(document, indent=2) + "\n")
    second = delete_nodes(dataset, records, nodes)
    print(f"removed: {[node.path for node in second.removed]}")
    print(f"the folder of the label exists: {file.parent.exists()}")

    # 3. The delete runs again with the same node to delete and the same records.
    #    The label already no longer exists, and the disk does not change.
    third = delete_nodes(dataset, records, nodes)
    print(f"removed again: {[node.path for node in third.removed]}")

    return dataset, label, [first, second, third]


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
