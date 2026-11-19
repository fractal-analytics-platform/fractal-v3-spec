"""The mock runs from start to end, for OME-Zarr 0.5 and 1.x, and every
document that it writes follows its model."""

import json
from pathlib import Path

import pytest

from fractal_spec.models.node.v0x import DatasetDocument0x
from fractal_spec.models.node.v1x import (
    FRACTAL_EXTENSION_1X,
    CollectionDocument1x,
    FractalTrait1x,
    NodeDocument1x,
)
from mock.witnesses import (
    node_05,
    node_1x,
)

VERSIONS = ["0.5", "1.0"]
NODE = {"0.5": node_05, "1.0": node_1x}


def read(file: Path) -> dict:
    return json.loads(file.read_text())


# --- node ----------------------------------------------------------------------


def test_node_05_the_dataset_document_and_one_node_for_each_folder(tmp_path):
    _, records = node_05.build(str(tmp_path / "dataset"))
    document = read(tmp_path / "dataset" / "fractal_dataset.json")
    listed = DatasetDocument0x.model_validate(document).fractal.nodes
    assert [entry.name for entry in listed] == ["plate"]
    assert len({record.path for record in records}) == len(records) == 4
    assert [record.type for record in records] == ["collection", "plate", "well", "image"]
    assert all(record.type == record.fractal.role for record in records[1:])


def test_node_1x_every_collection_follows_the_model(tmp_path):
    node_1x.build(str(tmp_path / "dataset"))
    dataset = tmp_path / "dataset"
    for folder, listed in [("", ["plate"]), ("plate", ["A1"]), ("plate/A1", ["0"])]:
        document = CollectionDocument1x.model_validate(read(dataset / folder / "collection.json"))
        assert [entry.name for entry in document.ome.nodes] == listed
    well = read(dataset / "plate/A1/collection.json")["ome"]
    assert [trait["type"] for trait in well["traits"]] == [
        "well",
        "https://fractal.design/v3/trait",
    ]
    image = NodeDocument1x.model_validate(read(dataset / "plate/A1/0.zarr/zarr.json")["attributes"])
    assert image.ome.extensionManifest == (FRACTAL_EXTENSION_1X,)
    assert FractalTrait1x.model_validate(image.ome.traits[0].model_dump()).role == "image"


@pytest.mark.parametrize("version", VERSIONS)
def test_node_only_the_dataset_record_has_an_absolute_folder(tmp_path, version):
    here, first = NODE[version].build(str(tmp_path / "here"))
    there, second = NODE[version].build(str(tmp_path / "there"))
    assert first == second
    assert first[0].path == "."
    assert (here.folder, there.folder) == (str(tmp_path / "here"), str(tmp_path / "there"))
