"""The rules that the models state. No mock is needed."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from fractal_spec.models.changeset.common import JobMark, PrimaryHash, Provenance
from fractal_spec.models.changeset.v0x import FractalBlock0x
from fractal_spec.models.changeset.v1x import Changeset1x, CreatedNode1x
from fractal_spec.models.node.db import NodeRecord
from fractal_spec.models.node.v0x import Entry0x
from fractal_spec.models.node.v1x import Entry1x, Node1x
from fractal_spec.models.run.common import RunRequest
from fractal_spec.models.selection.common import Equals, RelatedSelection
from fractal_spec.models.task.common import (
    Accepts,
    Manifest,
    PrimaryArgument,
    SecondaryArgument,
    TaskDefinition,
    TaskRef,
)
from fractal_spec.models.workflow.common import Step, Workflow

PATH = {"type": "zarr", "format": "relative", "href": "plate.zarr"}
HASH = "0e4e25cdf4593ac6986835a5bc783b528b9c81397b513108bee45ff147c032c8"


def test_a_1x_entry_needs_an_id_and_a_0x_entry_has_none():
    with pytest.raises(ValidationError):
        Entry1x.model_validate({"type": "collection", "name": "plate", "path": PATH})
    with pytest.raises(ValidationError):
        Entry0x.model_validate({"type": "plate", "id": "a", "name": "plate", "path": PATH})


def test_a_task_has_a_primary_node_argument_and_a_name_is_one_node_argument():
    accepts = Accepts(type="multiscale")
    task = {"name": "t", "command": "t", "ome_zarr_version": "1.0", "parameters": {}}
    with pytest.raises(ValidationError, match="primary"):
        TaskDefinition(**task, secondary={"image": SecondaryArgument(accepts=accepts)})
    with pytest.raises(ValidationError, match="primary and a secondary"):
        TaskDefinition(
            **task,
            primary=PrimaryArgument(name="image", accepts=accepts),
            secondary={"image": SecondaryArgument(accepts=accepts)},
        )


def test_two_steps_of_a_workflow_do_not_have_the_same_id():
    task = TaskRef(package="p", name="t", version="1")
    step = {"id": "segment", "name": "s", "task": task, "primary": {"type": "dataset"}}
    with pytest.raises(ValidationError, match="same id"):
        Workflow(steps=[Step(**step, parameters={}), Step(**step, parameters={"a": 1})])


def test_a_selection_names_only_earlier_steps():
    task = TaskRef(package="p", name="t", version="1")
    convert = Step(id="convert", name="c", task=task, parameters={}, primary={"type": "dataset"})
    segment = Step(
        id="segment",
        name="s",
        task=task,
        parameters={},
        primary={"type": "from", "steps": ["convert"]},
    )
    Workflow(steps=[convert, segment])
    for steps in [[segment, convert], [segment]]:
        with pytest.raises(ValidationError, match="not an earlier step"):
            Workflow(steps=steps)
    with pytest.raises(ValidationError, match="twice"):
        Step(**{**segment.model_dump(), "primary": {"type": "from", "steps": ["a", "a"]}})


def test_a_1x_changeset_always_names_the_collection():
    node = CreatedNode1x(type="multiscale", id="a", path="x.zarr")
    with pytest.raises(ValidationError):
        Changeset1x(type="add_node", node=node)


def test_the_0x_roles_are_a_closed_list():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    made = {
        "hash": HASH,
        "promise": "label",
        "provenance": Provenance(scheme=1, task=task, parameters={}, primary=primary),
        "job_mark": JobMark(run=uuid4(), job=uuid4()),
    }
    FractalBlock0x(role="label", **made)
    for role in ["organoid", "image_container"]:
        with pytest.raises(ValidationError):
            FractalBlock0x(role=role, **made)


def test_only_the_dataset_has_a_node_record_without_provenance():
    NodeRecord(path=".", type="collection", name="dataset", hash=HASH)
    with pytest.raises(ValidationError, match="enters through a job"):
        NodeRecord(path="plate.zarr", type="plate", name="plate", hash=HASH)
    with pytest.raises(ValidationError, match="the dataset has no promise"):
        NodeRecord(path=".", type="collection", name="dataset", hash=HASH, promise="plate")


def test_a_provenance_names_a_node_by_its_hash_and_has_no_step():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    Provenance(scheme=1, task=task, parameters={}, primary=primary, secondary={"many": [HASH]})
    with pytest.raises(ValidationError):
        Provenance(scheme=1, task=task, parameters={}, primary=primary, step="segment")
    with pytest.raises(ValidationError):
        Provenance(scheme=1, task=task, parameters={}, primary={"name": "image", "node": "a"})


def test_a_1x_node_document_allows_other_fields_and_is_not_a_collection():
    Node1x.model_validate({"version": "1.0", "type": "multiscale", "id": "a", "multiscale": {}})
    with pytest.raises(ValidationError):
        Node1x.model_validate({"version": "1.0", "type": "collection", "id": "a"})
    with pytest.raises(ValidationError):
        Node1x.model_validate({"version": "1.0", "type": "multiscale"})


def test_a_predicate_reads_an_attribute_of_the_node_record():
    Equals(type="equals", attribute="values.row", value="B")
    for attribute in ["acquisition", "values.", "ome.plate"]:
        with pytest.raises(ValidationError, match="type, name, role or values"):
            Equals(type="equals", attribute=attribute, value="B")


def test_a_walk_starts_at_a_node_of_the_step_and_ends_at_named_steps():
    task = TaskRef(package="p", name="t", version="1")
    step = {"id": "s", "name": "s", "task": task, "parameters": {}}
    dataset = {"type": "dataset"}

    def related(anchor=None):
        path = [{"type": "ancestor_of", "steps": ["a"]}, {"type": "derived_from", "steps": ["a"]}]
        return {"type": "related", "anchor": anchor, "path": path}

    Step(**step, primary=dataset, secondary={"x": related(), "y": related("x")})
    with pytest.raises(ValidationError):
        Step(**step, primary=related())
    with pytest.raises(ValidationError, match="not a secondary"):
        Step(**step, primary=dataset, secondary={"x": related("image")})
    with pytest.raises(ValidationError, match="cycle"):
        Step(**step, primary=dataset, secondary={"x": related("y"), "y": related("x")})
    with pytest.raises(ValidationError):
        RelatedSelection(type="related", path=[{"type": "derived_from"}])
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(steps=[Step(**step, primary=dataset, secondary={"x": related()})])


def test_a_predicate_on_the_derived_nodes_names_an_earlier_step():
    task = TaskRef(package="p", name="t", version="1")
    derived = {"type": "has_derived", "steps": ["check"]}
    convert = Step(id="convert", name="c", task=task, parameters={}, primary={"type": "dataset"})
    check = Step(**{**convert.model_dump(), "id": "check"})
    images = {"type": "from", "steps": ["convert"], "where": [derived]}
    segment = Step(id="segment", name="s", task=task, parameters={}, primary=images)
    Workflow(steps=[convert, check, segment])
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(steps=[convert, segment, check])
    # The condition of an arm and a condition of the exclude follow the same rule.
    arm = {"when": {"where": [derived]}, "parameters": {}}
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(steps=[convert, Step(**{**convert.model_dump(), "id": "x", "arms": [arm]})])
    exclude = [{"where": [derived]}]
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(steps=[convert, Step(**{**convert.model_dump(), "id": "x", "exclude": exclude})])
    # The predicates on a derived node read attributes only.
    with pytest.raises(ValidationError):
        Step(
            **{
                **segment.model_dump(),
                "primary": {**images, "where": [{**derived, "where": [derived]}]},
            }
        )


def test_a_node_argument_accepts_a_type_and_predicates_on_attributes():
    role = {"type": "equals", "attribute": "role", "value": "label"}
    Accepts(type="multiscale", where=[role])
    with pytest.raises(ValidationError):
        Accepts(type="multiscale", where=[{"type": "has_derived", "steps": ["a"]}])


def test_a_manifest_has_one_task_definition_for_a_name_and_a_version():
    accepts = Accepts(type="image")
    task = TaskDefinition(
        name="t",
        command="t",
        ome_zarr_version="0.5",
        primary=PrimaryArgument(name="image", accepts=accepts),
        parameters={},
    )
    other = task.model_copy(update={"ome_zarr_version": "1.0"})
    Manifest(package="p", version="1", tasks=[task, other])
    with pytest.raises(ValidationError, match="two task definitions"):
        Manifest(package="p", version="1", tasks=[task, task])


def test_a_run_request_names_a_dataset_and_has_no_scope():
    assert RunRequest(dataset="screen").again == ()
    RunRequest(dataset="screen", again=["convert"])
    with pytest.raises(ValidationError):
        RunRequest(dataset="screen", scope={"nodes": [{"path": "plate.zarr/A/1"}]})


def test_the_dataset_is_never_buried():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    made = {
        "hash": HASH,
        "promise": "table",
        "provenance": Provenance(scheme=1, task=task, parameters={}, primary=primary),
        "job_mark": JobMark(run=uuid4(), job=uuid4()),
    }
    NodeRecord(path="a/tables/t", type="table", name="t", buried=True, **made)
    with pytest.raises(ValidationError, match="never buried"):
        NodeRecord(path=".", type="collection", name="dataset", hash=HASH, buried=True)
