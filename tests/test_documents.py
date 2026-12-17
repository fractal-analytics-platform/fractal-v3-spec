"""The examples in the pages follow the models."""

import hashlib
import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from fractal_spec.generate import SCHEMAS
from fractal_spec.models.changeset.common import AddValue, JobProvenance, ProbeProvenance
from fractal_spec.models.changeset.v0x import AddNode0x
from fractal_spec.models.changeset.v1x import AddNode1x
from fractal_spec.models.node.v1x import Entry1x
from fractal_spec.models.selection.common import FromSelection, RelatedSelection
from fractal_spec.models.task.common import ExactOutput, MaybeOutput
from fractal_spec.models.workflow.common import Step

DOCS = Path(__file__).parent.parent / "docs"
MODELS = [
    *SCHEMAS.values(),
    AddNode0x,
    AddNode1x,
    Entry1x,
    JobProvenance,
    ProbeProvenance,
    AddValue,
    ExactOutput,
    MaybeOutput,
    Step,
    FromSelection,
    RelatedSelection,
]

EXAMPLES = [
    (file.name, block)
    for file in sorted(DOCS.glob("*.md"))
    for block in re.findall(r"```json\n(\{.*?\})\n```", file.read_text(), re.DOTALL)
]


def follows(model, example: dict) -> bool:
    try:
        model.model_validate(example)
    except ValidationError:
        return False
    return True


@pytest.mark.parametrize(("document", "block"), EXAMPLES)
def test_a_json_example_of_a_document_follows_a_model(document, block):
    example = json.loads(block)
    assert any(follows(model, example) for model in MODELS), f"{document}: {block[:60]}"


def test_the_documents_have_json_examples():
    assert len(EXAMPLES) >= 4


def test_the_hashes_of_a_prediction_follow_the_predict_request():
    blocks = [json.loads(block) for name, block in EXAMPLES if name == "output.md"]
    (request,) = [block for block in blocks if "ancestors" in block]
    (prediction,) = [block for block in blocks if "readable" in block]
    # The task definition is the definition of the task that the request names.
    with pytest.raises(ValidationError, match="not the definition of measure"):
        other = {**request, "task": {**request["task"], "name": "measure"}}
        SCHEMAS["predict-request"].model_validate(other)
    # The primary node has the name of the primary node argument of the definition.
    with pytest.raises(ValidationError, match="container is not the primary node argument"):
        other = {**request, "primary": {**request["primary"], "name": "container"}}
        SCHEMAS["predict-request"].model_validate(other)
    request = SCHEMAS["predict-request"].model_validate(request)
    # 1. The job: the hash of the provenance, with the default node of ``container``.
    (well,) = request.ancestors
    assert prediction["secondary"] == {"container": {"path": well.path}}
    provenance = {
        "scheme": 1,
        "task": request.task.model_dump(),
        "parameters": prediction["parameters"],
        "primary": {"name": request.primary.name, "node": request.primary.node.hash},
        "secondary": {"container": {"node": well.hash}},
    }
    text = json.dumps(provenance, sort_keys=True, separators=(",", ":"))
    job = hashlib.sha256(text.encode()).hexdigest()
    assert prediction["job_hash"] == job
    # 2. The node of the exact output: the hash of the job, the path and the id.
    node = {"job": job, "path": prediction["outputs"]["label"]["path"], "id": None}
    text = json.dumps(node, sort_keys=True, separators=(",", ":"))
    assert prediction["outputs"]["label"]["hash"] == hashlib.sha256(text.encode()).hexdigest()
    # 3. The name and the path: the filled templates, below the node of ``in``.
    assert (
        prediction["outputs"]["label"]["path"]
        == f"{well.path}/{request.primary.node.name}_nuclei.zarr"
    )


EXPECTED = {
    "task-package.md": ["Manifest"],
    "runner.md": ["JobUpdate"],
    "run.md": ["Plan", "Preview"],
    "run-records.md": ["ProbeRecord"],
    "server.md": ["RunRequest"],
    "apply.md": ["ApplyInput", "ApplyResult", "Entry1x"],
    "sync.md": ["SyncInput", "SyncResult"],
    "delete.md": ["DeleteInput", "DeleteResult", "StoredDelete"],
    "clear.md": ["Plan", "ClearInput", "LedgerLine", "ClearResult"],
    "ledger.md": ["LedgerLine"] * 5,
}


def test_the_hashes_of_a_probe_in_the_ledger_follow_the_rules_of_the_node_chapter():
    blocks = [json.loads(block) for name, block in EXAMPLES if name == "ledger.md"]
    (probe,) = [block for block in blocks if "scan" in block.get("provenance", {})]
    (unit,) = [block for block in blocks if block.get("type") == "auxiliary"]

    def hash_of(document):
        text = json.dumps(document, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode()).hexdigest()

    # 1. The probe: the hash of its provenance. The node line of the unit names it.
    assert probe["hash"] == unit["job_hash"] == hash_of(probe["provenance"])
    # 2. The unit: the hash of what the node is, with its value.
    node = {"type": "auxiliary", "role": "unit", "name": unit["name"], "path": unit["path"]}
    assert unit["hash"] == hash_of({"scheme": 1, "node": {**node, "value": unit["value"]}})
    assert unit["hash"] in probe["nodes"]
    # 3. The well of the unit: a collection has no value.
    well = {"type": "collection", "role": "well", "name": "B3", "path": unit["path"]}
    assert hash_of({"scheme": 1, "node": {**well, "value": None}}) in probe["nodes"]


def test_the_examples_of_the_scan_page_follow_the_models_of_the_scan():
    blocks = [json.loads(block) for name, block in EXAMPLES if name == "scan.md"]
    task, given, plate, unit, workflow, request, job, provenance, result = blocks
    SCHEMAS["scan-task"].model_validate(task)
    SCHEMAS["scan-input"].model_validate(given)
    AddNode1x.model_validate(plate)
    AddValue.model_validate(unit)
    SCHEMAS["workflow"].model_validate(workflow)
    SCHEMAS["scan-request"].model_validate(request)
    SCHEMAS["probe-job"].model_validate(job)
    assert (job["scan"], job["task"], job["parameters"]) == (
        provenance["scan"],
        provenance["task"],
        provenance["parameters"],
    )
    ProbeProvenance.model_validate(provenance)
    SCHEMAS["scan-result"].model_validate(result)
    # The scan and its probe name the same scan task and the same parameters.
    (scan,) = workflow["scans"]
    assert (provenance["scan"], provenance["task"]) == (scan["id"], scan["task"])
    assert provenance["parameters"] == scan["parameters"] == given["parameters"]


@pytest.mark.parametrize("document", EXPECTED)
def test_the_example_of_a_new_document_follows_its_own_model(document):
    blocks = [block for name, block in EXAMPLES if name == document]
    models = {model.__name__: model for model in MODELS}
    assert len(blocks) == len(EXPECTED[document])
    for block, name in zip(blocks, EXPECTED[document], strict=True):
        models[name].model_validate(json.loads(block))


def test_the_examples_of_the_selection_chapter_follow_the_new_models():
    blocks = [json.loads(block) for name, block in EXAMPLES if name == "selection.md"]
    counts = [block for block in blocks if "primary" in block and "step" in block]
    assert any(follows(SCHEMAS["selection-counts"], block) for block in counts)
    derived = [block for block in blocks if "has_derived" in json.dumps(block)]
    assert derived and all(follows(FromSelection, block) for block in derived)


def test_the_hashes_of_the_node_chapter_follow_the_rules_of_the_chapter():
    page = (DOCS / "node.md").read_text()
    blocks = [json.loads(block) for name, block in EXAMPLES if name == "node.md"]
    (provenance,) = [block for block in blocks if "scheme" in block]
    # The values of the example have one form, so sorted keys and no white space
    # give the canonical form of RFC 8785.
    # 1. The dataset.
    text = json.dumps({"dataset": True, "scheme": 1}, sort_keys=True, separators=(",", ":"))
    assert text in page
    assert hashlib.sha256(text.encode()).hexdigest() in (DOCS / "sync.md").read_text()
    # 2. The job: the hash of the provenance, without the path and the id of
    #    each node.
    assert JobProvenance.model_validate(provenance).primary.path == "plate/A1/0.zarr"
    del provenance["primary"]["path"], provenance["secondary"]["container"]["path"]
    assert provenance["secondary"] == {"container": {"node": provenance["secondary"]["container"]["node"]}}
    text = json.dumps(provenance, sort_keys=True, separators=(",", ":"))
    job = hashlib.sha256(text.encode()).hexdigest()
    assert f"The hash of the job is\n`{job}`" in page
    # 3. The node: the hash of the job, the path and the id.
    node = {"job": job, "path": "plate/A1/0_nuclei.zarr", "id": None}
    text = json.dumps(node, sort_keys=True, separators=(",", ":"))
    assert text in page
    assert f"The hash of the node is\n`{hashlib.sha256(text.encode()).hexdigest()}`" in page
    # 4. A node with its hash from the node: what the node is, and no job.
    well = {"type": "collection", "role": "well", "name": "A1", "path": "plate/A1", "value": None}
    text = json.dumps({"scheme": 1, "node": well}, sort_keys=True, separators=(",", ":"))
    assert text in page
    assert f"The hash of the well is\n`{hashlib.sha256(text.encode()).hexdigest()}`" in page


def test_each_link_to_the_glossary_names_an_entry_of_the_glossary():
    anchors = set(re.findall(r'<a id="([^"]+)"></a>', (DOCS / "glossary.md").read_text()))
    for file in sorted(DOCS.glob("*.md")):
        targets = set(re.findall(r"\(glossary\.md#([^)]+)\)", file.read_text()))
        assert targets <= anchors, f"{file.name}: {sorted(targets - anchors)}"
