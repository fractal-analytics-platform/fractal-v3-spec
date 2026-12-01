"""The examples in the documents follow the models."""

import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from fractal_spec.generate import SCHEMAS
from fractal_spec.models.changeset.v0x import Changeset0x
from fractal_spec.models.changeset.v1x import Changeset1x
from fractal_spec.models.node.v1x import Entry1x
from fractal_spec.models.selection.common import FromSelection, RelatedSelection
from fractal_spec.models.workflow.common import Step

DOCS = Path(__file__).parent.parent / "docs"
MODELS = [
    *SCHEMAS.values(),
    Changeset0x,
    Changeset1x,
    Entry1x,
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


EXPECTED = {
    "converter.md": ["RunRequest"],
    "task-package.md": ["Manifest"],
    "runner.md": ["JobUpdate"],
    "server.md": ["RunRequest"],
    "sync.md": ["SyncResult"],
    "bury.md": ["Graveyard"],
}


@pytest.mark.parametrize("document", EXPECTED)
def test_the_example_of_a_new_document_follows_its_own_model(document):
    blocks = [block for name, block in EXAMPLES if name == document]
    models = {model.__name__: model for model in SCHEMAS.values()}
    assert len(blocks) == len(EXPECTED[document])
    for block, name in zip(blocks, EXPECTED[document], strict=True):
        models[name].model_validate(json.loads(block))


def test_the_examples_of_the_selection_chapter_follow_the_new_models():
    blocks = [json.loads(block) for name, block in EXAMPLES if name == "selection.md"]
    counts = [block for block in blocks if "primary" in block and "step" in block]
    assert any(follows(SCHEMAS["selection-counts"], block) for block in counts)
    derived = [block for block in blocks if "has_derived" in json.dumps(block)]
    assert derived and all(follows(FromSelection, block) for block in derived)
