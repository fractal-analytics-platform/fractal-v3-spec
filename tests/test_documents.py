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
