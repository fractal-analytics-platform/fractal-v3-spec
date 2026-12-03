"""The example script of the delete chapter, for OME-Zarr 1.x.

The dataset of the apply example has one label with a ledger entry and one
applied job. The delete receives that label in its delete input, two times:

- The delete writes the state ``gone`` in the ledger, removes the label from its
  list and removes its folder. The delete result names the label, and the job
  that is no longer applied.
- The delete runs again with the same delete input. The dataset does not change,
  and the delete result is the same.

See ``docs/delete.md``.

    uv run python -m mock.examples.delete_1x
"""

import json
import shutil
from pathlib import Path

from fractal_spec.models.apply.common import ApplyResult
from fractal_spec.models.delete.common import DeleteInput, DeleteResult
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord
from mock.examples import apply_1x
from mock.framework.delete_1x import delete_nodes

OUT = Path(__file__).parent / "out" / "delete_1x"


def run(root: str) -> tuple[DatasetRecord, ApplyResult, list[DeleteResult]]:
    """Write the dataset of the apply example in ``<root>/dataset``, then delete
    its label two times. Return the dataset record, the apply result and the two
    delete results."""
    dataset, _, applied = apply_1x.run(root)
    (label,) = applied.records
    ledger = Path(dataset.folder) / "fractal" / "ledger.jsonl"

    # 1. The delete input: the dataset record and the node reference of the
    #    label. The delete receives no node record.
    delete_input = DeleteInput(dataset=dataset, nodes=[NodeRef(path=label.path, id=label.id)])

    # 2. The delete removes the label. The job of the label is no longer applied.
    first = delete_nodes(delete_input)
    print(f"removed: {[node.path for node in first.removed]}")
    print(f"no longer applied: {[job[:12] for job in first.job_hashes]}")
    print(f"the last line of the ledger: {json.loads(ledger.read_text().splitlines()[-1])}")
    print(f"the folder of the label exists: {(Path(dataset.folder) / label.path).exists()}")

    # 3. The delete runs again with the same delete input. The label already no
    #    longer exists, and the delete writes nothing.
    second = delete_nodes(delete_input)
    print(f"removed again: {[node.path for node in second.removed]}")

    return dataset, applied, [first, second]


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
