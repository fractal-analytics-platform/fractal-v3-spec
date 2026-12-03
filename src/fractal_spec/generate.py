"""Generate the JSON Schemas from the models.

python -m fractal_spec.generate            write schemas/
python -m fractal_spec.generate --check    fail if schemas/ is out of date
"""

import json
import sys
from pathlib import Path

from fractal_spec.models.apply.common import ApplyInput, ApplyResult
from fractal_spec.models.changeset.v0x import FractalBlock0x, JobResult0x, TaskOutput0x
from fractal_spec.models.changeset.v1x import (
    JobMarkTrait1x,
    JobResult1x,
    ProvenanceTrait1x,
    TaskOutput1x,
)
from fractal_spec.models.clear.common import ClearInput, ClearResult
from fractal_spec.models.delete.common import DeleteInput, DeleteResult
from fractal_spec.models.ledger.common import LedgerLine
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.node.v0x import DatasetDocument0x
from fractal_spec.models.node.v1x import (
    CollectionDocument1x,
    FractalTrait1x,
    NodeDocument1x,
)
from fractal_spec.models.run.common import (
    Plan,
    Preview,
    RunRequest,
    ScanRequest,
    ScanResult,
    StepCounts,
)
from fractal_spec.models.run.db import (
    JobRecord,
    JobUpdate,
    ProbeRecord,
    RunRecord,
    StoredDelete,
)
from fractal_spec.models.selection.common import SelectionCounts
from fractal_spec.models.sync.common import SyncInput, SyncResult
from fractal_spec.models.task.common import (
    Job,
    Manifest,
    Prediction,
    PredictRefusal,
    PredictRequest,
    ProbeJob,
    ScanInput,
    ScanTask,
    TaskDefinition,
    TaskInput,
)
from fractal_spec.models.workflow.common import Workflow

SCHEMAS = {
    "node-record": NodeRecord,
    "dataset-record": DatasetRecord,
    "dataset-0x": DatasetDocument0x,
    "collection-1x": CollectionDocument1x,
    "node-1x": NodeDocument1x,
    "fractal-trait-1x": FractalTrait1x,
    "task-definition": TaskDefinition,
    "scan-task": ScanTask,
    "manifest": Manifest,
    "job": Job,
    "probe-job": ProbeJob,
    "task-input": TaskInput,
    "scan-input": ScanInput,
    "predict-request": PredictRequest,
    "prediction": Prediction,
    "predict-refusal": PredictRefusal,
    "task-output-0x": TaskOutput0x,
    "task-output-1x": TaskOutput1x,
    "job-result-0x": JobResult0x,
    "job-result-1x": JobResult1x,
    "fractal-block-0x": FractalBlock0x,
    "apply-input": ApplyInput,
    "apply-result": ApplyResult,
    "delete-input": DeleteInput,
    "delete-result": DeleteResult,
    "clear-input": ClearInput,
    "clear-result": ClearResult,
    "ledger-line": LedgerLine,
    "sync-input": SyncInput,
    "sync-result": SyncResult,
    "selection-counts": SelectionCounts,
    "run-request": RunRequest,
    "scan-request": ScanRequest,
    "scan-result": ScanResult,
    "plan": Plan,
    "preview": Preview,
    "step-counts": StepCounts,
    "run-record": RunRecord,
    "job-record": JobRecord,
    "probe-record": ProbeRecord,
    "job-update": JobUpdate,
    "stored-delete": StoredDelete,
    "provenance-trait-1x": ProvenanceTrait1x,
    "job-mark-trait-1x": JobMarkTrait1x,
    "workflow": Workflow,
}
"""Each schema file, by name, and the model it comes from."""


def generate() -> dict[str, str]:
    """The text of each schema file, by file name."""
    return {
        f"{name}.schema.json": json.dumps(_one_line(model.model_json_schema()), indent=2) + "\n"
        for name, model in SCHEMAS.items()
    }


def _one_line(schema):
    """The schema, with every description on one line."""
    if isinstance(schema, list):
        return [_one_line(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    return {
        key: " ".join(value.split())
        if key == "description" and isinstance(value, str)
        else _one_line(value)
        for key, value in schema.items()
    }


def stale(folder: Path) -> list[str]:
    """The files in ``folder`` that differ from what the models generate."""
    expected = generate()
    present = {file.name for file in folder.glob("*.schema.json")}
    changed = [
        name
        for name, text in expected.items()
        if name not in present or (folder / name).read_text() != text
    ]
    return sorted(changed + list(present - set(expected)))


def main() -> int:
    folder = Path("schemas")
    if "--check" in sys.argv:
        names = stale(folder)
        for name in names:
            print(f"out of date: {folder / name}")
        return 1 if names else 0
    folder.mkdir(exist_ok=True)
    for name, text in generate().items():
        (folder / name).write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
