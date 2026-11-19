"""The rules that the models state. No mock is needed."""

import pytest
from pydantic import ValidationError

from fractal_spec.models.node.v0x import Entry0x
from fractal_spec.models.node.v1x import Entry1x, Node1x
from fractal_spec.models.task.common import Accepts, NodeArgument, TaskDefinition

PATH = {"type": "zarr", "format": "relative", "href": "plate.zarr"}


def test_a_1x_entry_needs_an_id_and_a_0x_entry_has_none():
    with pytest.raises(ValidationError):
        Entry1x.model_validate({"type": "collection", "name": "plate", "path": PATH})
    with pytest.raises(ValidationError):
        Entry0x.model_validate({"type": "plate", "id": "a", "name": "plate", "path": PATH})


def test_a_task_needs_a_node_argument_that_is_not_optional():
    optional = NodeArgument(accepts=Accepts(type="multiscale"), optional=True)
    for nodes in [{}, {"image": optional}]:
        with pytest.raises(ValidationError, match="not optional"):
            TaskDefinition(
                name="t",
                command="t",
                ome_zarr_version="0.5",
                nodes=nodes,
                parameters={},
            )


def test_a_1x_node_document_allows_other_fields_and_is_not_a_collection():
    Node1x.model_validate({"version": "1.0", "type": "multiscale", "id": "a", "multiscale": {}})
    with pytest.raises(ValidationError):
        Node1x.model_validate({"version": "1.0", "type": "collection", "id": "a"})
    with pytest.raises(ValidationError):
        Node1x.model_validate({"version": "1.0", "type": "multiscale"})
