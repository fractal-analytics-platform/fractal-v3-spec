"""The rules that the models state. No mock is needed."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from fractal_spec.models.apply.common import ApplyInput, ApplyResult, Refusal
from fractal_spec.models.changeset.common import (
    AddValue,
    JobMark,
    JobProvenance,
    PrimaryHash,
    ProbeProvenance,
)
from fractal_spec.models.changeset.v0x import FractalBlock0x
from fractal_spec.models.changeset.v1x import AddNode1x, CreatedNode1x
from fractal_spec.models.clear.common import ClearInput, ClearResult
from fractal_spec.models.delete.common import DeleteInput, DeleteResult
from fractal_spec.models.ledger.common import JobLine, LedgerLine, NodeLine, StateLine
from fractal_spec.models.node.db import NodeRecord
from fractal_spec.models.node.v0x import Entry0x
from fractal_spec.models.node.v1x import Entry1x, Node1x
from fractal_spec.models.run.common import (
    Plan,
    Preview,
    RunRequest,
    ScanRequest,
    ScanResult,
    StepCounts,
    StepState,
)
from fractal_spec.models.run.db import JobRecord, JobUpdate, ProbeRecord, StoredDelete
from fractal_spec.models.selection.common import Equals, FromSelection, RelatedSelection
from fractal_spec.models.sync.common import SyncInput, SyncResult
from fractal_spec.models.task.common import (
    Accepts,
    Job,
    Manifest,
    PrimaryArgument,
    ProbeJob,
    ScanInput,
    ScanTask,
    SecondaryArgument,
    TaskDefinition,
    TaskRef,
)
from fractal_spec.models.workflow.common import Step, Workflow

PATH = {"type": "zarr", "format": "relative", "href": "plate.zarr"}
HASH = "ee4848049690995f461ed21488ba7b74c4917d69bd024bc4679d2737431a1912"


def test_a_1x_entry_needs_an_id_and_a_0x_entry_has_none():
    with pytest.raises(ValidationError):
        Entry1x.model_validate({"type": "collection", "name": "plate", "path": PATH})
    with pytest.raises(ValidationError):
        Entry0x.model_validate({"type": "plate", "id": "a", "name": "plate", "path": PATH})


def test_a_task_has_a_primary_node_argument_and_a_name_is_one_node_argument():
    accepts = Accepts(type="multiscale")
    task = {"name": "t", "command": "t", "ome_zarr_version": "1.0", "parameters": {}}
    task["other_outputs"] = False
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
    step = {"id": "segment", "name": "s", "task": task, "primary": {"from": [{"dataset": True}]}}
    with pytest.raises(ValidationError, match="same id"):
        Workflow(steps=[Step(**step, parameters={}), Step(**step, parameters={"a": 1})])


def test_a_selection_names_only_earlier_steps():
    task = TaskRef(package="p", name="t", version="1")
    convert = Step(
        id="convert", name="c", task=task, parameters={}, primary={"from": [{"dataset": True}]}
    )
    segment = Step(
        id="segment",
        name="s",
        task=task,
        parameters={},
        primary={"from": [{"step": "convert"}]},
    )
    Workflow(steps=[convert, segment])
    for steps in [[segment, convert], [segment]]:
        with pytest.raises(ValidationError, match="not an earlier step"):
            Workflow(steps=steps)
    with pytest.raises(ValidationError, match="twice"):
        Step(**{**segment.model_dump(), "primary": {"from": [{"step": "a"}, {"step": "a"}]}})
    # One step with two outputs is two entries. The dataset is an entry too.
    label, table = {"step": "a", "output": "label"}, {"step": "a", "output": "table"}
    FromSelection(**{"from": [label, table, {"dataset": True}]})
    with pytest.raises(ValidationError):
        FromSelection(**{"from": [{"dataset": False}]})
    with pytest.raises(ValidationError):
        FromSelection(**{"from": []})


def test_a_workflow_has_scans_and_a_from_names_a_scan():
    init = TaskRef(package="p", name="convert_init", version="1")
    task = TaskRef(package="p", name="t", version="1")
    scan = {"id": "convert_init", "task": init, "parameters": {"raw_path": "/raw/screen"}}
    units = {"scan": "convert_init", "output": "unit"}
    wells = {"scan": "convert_init", "output": "well"}
    convert = Step(id="convert", name="c", task=task, parameters={}, primary={"from": [units]})
    # A step can name a scan in every ``from``: a selection, a relation, a predicate.
    table = Step(
        id="well_table",
        name="w",
        task=task,
        parameters={},
        primary={
            "from": [wells],
            "where": {"not": {"type": "has_derived", "from": [{"scan": "convert_init"}]}},
        },
        secondary={"plate": {"related": [{"type": "ancestor_of", "from": [wells]}]}},
    )
    workflow = Workflow(scans=[scan], steps=[convert, table])
    assert workflow.model_dump()["steps"][0]["primary"]["from"] == (units,)
    assert Workflow(steps=[]).scans == ()
    # A scan is an id, a task and parameters, and nothing else.
    for more in [{"name": "Find the images"}, {"temporary": True}, {"primary": {"from": [units]}}]:
        with pytest.raises(ValidationError):
            Workflow(scans=[{**scan, **more}], steps=[])
    # The workflow holds the scan that an entry names, and one id is one scan or one step.
    with pytest.raises(ValidationError, match="no such scan"):
        Workflow(steps=[convert])
    with pytest.raises(ValidationError, match="same id"):
        Workflow(scans=[scan, scan], steps=[])
    with pytest.raises(ValidationError, match="same id"):
        Workflow(scans=[{**scan, "id": "convert"}], steps=[convert])
    # A source holds entries of steps only.
    with pytest.raises(ValidationError):
        Workflow(scans=[scan], steps=[convert], sources={"units": [units]})


def test_a_1x_changeset_always_names_the_collection():
    node = CreatedNode1x(type="multiscale", id="a", name="x", path="x.zarr")
    with pytest.raises(ValidationError):
        AddNode1x(type="add_node", node=node)


def test_the_0x_roles_are_a_closed_list():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    made = {
        "hash": HASH,
        "output": "label",
        "provenance": JobProvenance(scheme=1, task=task, parameters={}, primary=primary),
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
    with pytest.raises(ValidationError, match="the dataset has no output"):
        NodeRecord(path=".", type="collection", name="dataset", hash=HASH, output="plate")


def test_an_auxiliary_node_is_a_small_value_with_no_folder():
    region = {"type": "add_value", "output": "region", "key": "t0", "parent": {"path": "a"}}
    AddValue(**region, value={"t": 0})
    # The changeset states the Fractal trait of the node, with its role.
    assert AddValue(**region, value={"t": 0}, fractal={"role": "region"}).fractal.role == "region"
    with pytest.raises(ValidationError, match="at most"):
        AddValue(**region, value={"text": "a" * 20000})
    with pytest.raises(ValidationError):
        AddValue(**region, value=[0])
    task = TaskRef(package="p", name="t", version="1")
    made = {
        "hash": HASH,
        "provenance": JobProvenance(
            scheme=1, task=task, parameters={}, primary=PrimaryHash(name="image", node=HASH)
        ),
        "job_mark": JobMark(run=uuid4(), job=uuid4()),
    }
    # The node record holds the value. A node that no output declares has no output.
    NodeRecord(path="a", id="region/t0", type="auxiliary", name="t0", value={"t": 0}, **made)
    NodeRecord(path="a/b.zarr", type="multiscale", name="b", **made)


def test_a_provenance_names_a_node_by_its_hash_and_has_no_step():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    many = {"many": [{"node": HASH, "path": "a"}, {"node": HASH, "path": "a", "id": "region/t0"}]}
    JobProvenance(scheme=1, task=task, parameters={}, primary=primary, secondary=many)
    # The path and the id of a node are for a person, and a provenance is valid without them.
    JobProvenance(scheme=1, task=task, parameters={}, primary=primary, secondary={"one": {"node": HASH}})
    with pytest.raises(ValidationError):
        JobProvenance(scheme=1, task=task, parameters={}, primary=primary, secondary={"one": HASH})
    with pytest.raises(ValidationError):
        JobProvenance(scheme=1, task=task, parameters={}, primary=primary, step="segment")
    with pytest.raises(ValidationError):
        JobProvenance(scheme=1, task=task, parameters={}, primary={"name": "image", "node": "a"})


def test_a_1x_node_document_allows_other_fields_and_is_not_a_collection():
    Node1x.model_validate({"version": "1.0", "type": "multiscale", "id": "a", "multiscale": {}})
    with pytest.raises(ValidationError):
        Node1x.model_validate({"version": "1.0", "type": "collection", "id": "a"})
    with pytest.raises(ValidationError):
        Node1x.model_validate({"version": "1.0", "type": "multiscale"})


def test_a_predicate_reads_an_attribute_of_the_node_record():
    Equals(type="equals", attribute="values.row", value="B")
    Equals(type="equals", attribute="path", value="plate/B3/0.zarr")
    for attribute in ["acquisition", "values.", "ome.plate", "output"]:
        with pytest.raises(ValidationError, match="type, name, role, path or values"):
            Equals(type="equals", attribute=attribute, value="B")


def test_a_walk_starts_at_a_node_of_the_step_and_ends_at_named_steps():
    task = TaskRef(package="p", name="t", version="1")
    step = {"id": "s", "name": "s", "task": task, "parameters": {}}
    dataset = {"from": [{"dataset": True}]}

    def related(anchor=None):
        entries = [{"step": "a"}]
        walk = [{"type": "ancestor_of", "from": entries}, {"type": "derived_from", "from": entries}]
        return {"related": walk, "anchor": anchor}

    Step(**step, primary=dataset, secondary={"x": related(), "y": related("x")})
    with pytest.raises(ValidationError):
        Step(**step, primary=related())
    with pytest.raises(ValidationError, match="not a secondary"):
        Step(**step, primary=dataset, secondary={"x": related("image")})
    with pytest.raises(ValidationError, match="cycle"):
        Step(**step, primary=dataset, secondary={"x": related("y"), "y": related("x")})
    with pytest.raises(ValidationError):
        RelatedSelection(related=[{"type": "derived_from"}])
    with pytest.raises(ValidationError):
        RelatedSelection(related=[{"type": "derived_from", "from": [{"dataset": True}]}])
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(steps=[Step(**step, primary=dataset, secondary={"x": related()})])


def test_a_predicate_on_the_derived_nodes_names_an_earlier_step():
    task = TaskRef(package="p", name="t", version="1")
    derived = {"type": "has_derived", "from": [{"step": "check"}]}
    convert = Step(
        id="convert", name="c", task=task, parameters={}, primary={"from": [{"dataset": True}]}
    )
    check = Step(**{**convert.model_dump(), "id": "check"})
    images = {"from": [{"step": "convert"}], "where": {"not": {"any": [derived]}}}
    segment = Step(id="segment", name="s", task=task, parameters={}, primary=images)
    Workflow(steps=[convert, check, segment])
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(steps=[convert, segment, check])
    # The condition on a derived node reads attributes only.
    with pytest.raises(ValidationError):
        Step(
            **{
                **segment.model_dump(by_alias=True),
                "primary": {**images, "where": [{**derived, "where": [derived]}]},
            }
        )


def test_a_where_names_a_filter_of_the_workflow():
    task = TaskRef(package="p", name="t", version="1")
    convert = Step(
        id="convert", name="c", task=task, parameters={}, primary={"from": [{"dataset": True}]}
    )
    check = Step(**{**convert.model_dump(), "id": "check"})
    low = {"type": "equals", "attribute": "path", "value": ["plate/B3/0.zarr", "plate/C7/1.zarr"]}

    def segment(id, where):
        primary = {"from": [{"step": "convert", "output": "image"}], "where": where}
        return Step(id=id, name=id, task=task, parameters={}, primary=primary)

    steps = [
        convert,
        segment("segment", {"not": {"filter": "low"}}),
        segment("segment-low", {"filter": "low"}),
    ]
    Workflow(steps=steps, filters={"low": low})
    with pytest.raises(ValidationError, match="no such filter"):
        Workflow(steps=steps)
    with pytest.raises(ValidationError, match="names a filter"):
        Workflow(steps=steps, filters={"low": low, "other": {"not": {"filter": "low"}}})
    # A filter that names a step: the step is earlier than each step that names the filter.
    passed = {"type": "has_derived", "from": [{"step": "check"}]}
    Workflow(
        steps=[convert, check, segment("segment", {"filter": "passed"})], filters={"passed": passed}
    )
    with pytest.raises(ValidationError, match="not an earlier step"):
        Workflow(
            steps=[convert, segment("segment", {"filter": "passed"}), check],
            filters={"passed": passed},
        )
    # A condition that reads only attributes names no filter.
    with pytest.raises(ValidationError):
        segment("segment", {**passed, "where": {"filter": "low"}})
    with pytest.raises(ValidationError):
        Accepts(type="multiscale", where={"filter": "low"})


def test_a_from_names_a_source_of_the_workflow():
    task = TaskRef(package="p", name="t", version="1")
    convert = Step(
        id="convert", name="c", task=task, parameters={}, primary={"from": [{"dataset": True}]}
    )
    images = {"from": [{"step": "convert", "output": "image"}]}
    segment = Step(id="segment", name="s", task=task, parameters={}, primary=images)
    low = Step(**{**segment.model_dump(by_alias=True), "id": "segment-low"})
    labels = [{"step": "segment", "output": "label"}, {"step": "segment-low", "output": "label"}]
    entries = [{"source": "labels"}]
    # The three places of ``from``: a selection, a relation and a ``has_derived``.
    places = [
        {"primary": {"from": entries}},
        {
            "primary": images,
            "secondary": {"label": {"related": [{"type": "derived_from", "from": entries}]}},
        },
        {"primary": {**images, "where": {"type": "has_derived", "from": entries}}},
    ]
    for place in places:
        measure = Step(id="measure", name="m", task=task, parameters={}, **place)
        Workflow(steps=[convert, segment, low, measure], sources={"labels": labels})
        with pytest.raises(ValidationError, match="no such source"):
            Workflow(steps=[convert, segment, low, measure])
        with pytest.raises(ValidationError, match="not an earlier step"):
            Workflow(steps=[convert, segment, measure, low], sources={"labels": labels})
    # A source holds entries of steps only, and at least one.
    for wrong in [[], [{"dataset": True}], [{"source": "labels"}]]:
        with pytest.raises(ValidationError):
            Workflow(steps=[convert], sources={"labels": wrong})


def test_a_node_argument_accepts_a_type_and_predicates_on_attributes():
    role = {"type": "equals", "attribute": "role", "value": "label"}
    Accepts(type="multiscale", where=[role])
    Accepts(type="multiscale", where={"not": {"any": [role, {"all": [role]}]}})
    with pytest.raises(ValidationError):
        Accepts(type="multiscale", where=[{"type": "has_derived", "from": [{"step": "a"}]}])
    with pytest.raises(ValidationError):
        Accepts(type="multiscale", where={"not": {"type": "has_derived", "from": [{"step": "a"}]}})


def test_a_where_is_a_tree_of_three_predicates():
    row = {"type": "equals", "attribute": "values.row", "value": ["B", "C"]}
    path = {"type": "equals", "attribute": "path", "value": "plate/D4/0.zarr"}
    seen = {"type": "exists", "attribute": "values.acquisition"}
    tree = {"all": [{"any": [row, path]}, {"not": seen}]}
    entries = [{"step": "convert"}]
    selection = FromSelection(**{"from": entries, "where": tree})
    assert selection.model_dump(mode="json", exclude_defaults=True)["where"] == tree
    # A list at the top is an ``all``.
    FromSelection(**{"from": entries, "where": [row, {"not": seen}]})
    for gone in ["not_equals", "not_exists", "has_no_derived"]:
        with pytest.raises(ValidationError):
            FromSelection(**{"from": entries, "where": {**row, "type": gone}})
    for empty in [{"all": []}, {"any": []}, {"all": [row], "any": [row]}]:
        with pytest.raises(ValidationError):
            FromSelection(**{"from": entries, "where": empty})
    # A selection on the derived nodes, at every level of the tree.
    derived = {"type": "has_derived", "from": [{"step": "check", "output": "verdict"}]}
    FromSelection(**{"from": entries, "where": {"all": [row, {"not": derived}]}})


SEGMENT = {
    "name": "segment",
    "command": "segment",
    "ome_zarr_version": "1.0",
    "primary": {"name": "image", "accepts": {"type": "multiscale", "role": "image"}},
    "secondary": {
        "container": {
            "accepts": {"type": "collection"},
            "writable": True,
            "default": {"parent_of": "image"},
        }
    },
    "parameters": {
        "type": "object",
        "required": ["label_name"],
        "properties": {"label_name": {"type": "string"}, "threshold": {"type": "number"}},
    },
    "outputs": {
        "label": {
            "promise": "exact",
            "type": "multiscale",
            "role": "label",
            "in": "container",
            "name": "{image.name}_{label_name}",
            "path": "{image.name}_{label_name}.zarr",
        },
        "part": {"promise": "maybe", "type": "multiscale", "role": "image", "in": "container"},
    },
    "other_outputs": False,
}


def refused(match: str, **changed):
    with pytest.raises(ValidationError, match=match):
        TaskDefinition.model_validate({**SEGMENT, **changed})


def test_a_task_definition_states_its_outputs():
    task = TaskDefinition.model_validate(SEGMENT)
    assert task.model_dump()["outputs"]["label"]["in"] == "container"
    label, part = SEGMENT["outputs"]["label"], SEGMENT["outputs"]["part"]
    # The task definition always says if the task can create other nodes.
    refused("other_outputs", other_outputs=None)
    # An output is exact or maybe. Only an exact output has a name and a path.
    refused("promise", outputs={"label": {**label, "promise": "unknown"}})
    refused("name", outputs={"part": {**part, "name": "{image.name}_part"}})
    refused("has a path", outputs={"label": {**label, "path": None}})
    # An output goes inside a writable node argument.
    refused("not a writable", outputs={"label": {**label, "in": "image"}})


def test_a_template_reads_a_node_argument_or_a_required_parameter():
    label = SEGMENT["outputs"]["label"]
    for name in ["{image.role}", "{threshold}", "{absent}", "{container.name}{{x}}", "{"]:
        refused("label", outputs={"label": {**label, "name": name}})
    # A parameter that the schema does not require can be absent in a step.
    parameters = {**SEGMENT["parameters"], "required": []}
    refused("reads label_name", parameters=parameters)
    # A part of the schema with the wrong JSON type counts as absent.
    properties = SEGMENT["parameters"]["properties"]
    for wrong in [
        {"required": None},
        {"properties": None},
        {"properties": []},
        {"properties": {**properties, "label_name": "string"}},
    ]:
        refused("reads label_name", parameters={**SEGMENT["parameters"], **wrong})


def test_a_default_is_one_relation_from_the_primary_node():
    container = SEGMENT["secondary"]["container"]
    for default in [{"same_as": "image"}, {"ancestor_of": "image", "role": "plate"}]:
        TaskDefinition.model_validate(
            {**SEGMENT, "secondary": {"container": {**container, "default": default}}}
        )
    for default, match in [
        ({"parent_of": "image", "same_as": "image"}, "Extra inputs are not permitted"),
        ({"ancestor_of": "image"}, r"AncestorOf.role\n  Field required"),
        ({"parent_of": "container"}, "does not name the primary"),
    ]:
        refused(match, secondary={"container": {**container, "default": default}})
    refused("many nodes", secondary={"container": {**container, "many": True}})


def test_an_auxiliary_node_has_no_path_and_no_output_states_where_its_hash_comes_from():
    region = {"promise": "maybe", "type": "auxiliary", "role": "region", "in": "container"}
    TaskDefinition.model_validate({**SEGMENT, "outputs": {"region": region}})
    exact = {**region, "promise": "exact", "name": "one"}
    TaskDefinition.model_validate({**SEGMENT, "outputs": {"region": exact}})
    for wrong in [{**exact, "path": "one.json"}, {**region, "foreign": True}]:
        with pytest.raises(ValidationError):
            TaskDefinition.model_validate({**SEGMENT, "outputs": {"region": wrong}})
    refused("hash_from", outputs={"region": {**region, "hash_from": "node"}})


CONVERT_INIT = {
    "name": "convert_init",
    "command": "convert_init",
    "ome_zarr_version": "1.0",
    "parameters": {
        "type": "object",
        "required": ["raw_path", "plate_name"],
        "properties": {"raw_path": {"type": "string"}, "plate_name": {"type": "string"}},
    },
    "outputs": {
        "plate": {
            "promise": "exact",
            "type": "collection",
            "role": "plate",
            "name": "{plate_name}",
            "path": "{plate_name}.zarr",
        },
        "well": {"promise": "maybe", "type": "collection", "role": "well"},
        "unit": {"promise": "maybe", "type": "auxiliary", "role": "unit"},
    },
    "other_outputs": False,
}


def test_a_scan_task_has_no_node_argument_and_its_outputs_have_no_in():
    ScanTask.model_validate(CONVERT_INIT)
    plate, well = CONVERT_INIT["outputs"]["plate"], CONVERT_INIT["outputs"]["well"]

    def refused(match: str, **changed):
        with pytest.raises(ValidationError, match=match):
            ScanTask.model_validate({**CONVERT_INIT, **changed})

    # A scan task takes no node, and no output names a node argument.
    refused("primary", primary=SEGMENT["primary"])
    refused("in", outputs={"well": {**well, "in": "dataset"}})
    # A template reads only a required parameter that is a string or an integer.
    refused("reads dataset.name", outputs={"plate": {**plate, "name": "{dataset.name}"}})
    parameters = {**CONVERT_INIT["parameters"], "required": ["raw_path"]}
    refused("reads plate_name", parameters=parameters)
    # An output of a scan task can be foreign, and an auxiliary node cannot.
    ScanTask.model_validate({**CONVERT_INIT, "outputs": {"well": {**well, "foreign": True}}})
    unit = CONVERT_INIT["outputs"]["unit"]
    refused("not foreign", outputs={"unit": {**unit, "foreign": True}})
    # The scan input holds the folder of the dataset and the parameters, and no node.
    ScanInput(dataset_folder="/data/screen", parameters={"raw_path": "/raw/screen"})
    with pytest.raises(ValidationError):
        ScanInput(dataset_folder="/data/screen", parameters={}, primary={"name": "dataset"})


def test_a_manifest_has_one_task_definition_for_a_name_and_a_version():
    accepts = Accepts(type="image")
    task = TaskDefinition(
        name="t",
        command="t",
        ome_zarr_version="0.5",
        primary=PrimaryArgument(name="image", accepts=accepts),
        parameters={},
        other_outputs=False,
    )
    other = task.model_copy(update={"ome_zarr_version": "1.0"})
    Manifest(package="p", version="1", tasks=[task, other])
    with pytest.raises(ValidationError, match="two task definitions"):
        Manifest(package="p", version="1", tasks=[task, task])
    # The scan tasks are a second list, with the same rule and other names.
    scan = ScanTask.model_validate(CONVERT_INIT)
    older = scan.model_copy(update={"ome_zarr_version": "0.5"})
    assert Manifest(package="p", version="1", tasks=[task]).scan_tasks == ()
    Manifest(package="p", version="1", tasks=[task], scan_tasks=[scan, older])
    with pytest.raises(ValidationError, match="two definitions"):
        Manifest(package="p", version="1", tasks=[task], scan_tasks=[scan, scan])
    with pytest.raises(ValidationError, match="a task and a scan task"):
        Manifest(
            package="p",
            version="1",
            tasks=[task],
            scan_tasks=[scan.model_copy(update={"name": "t"})],
        )


def test_a_run_request_names_a_dataset_and_has_no_scope():
    RunRequest(dataset="screen")
    with pytest.raises(ValidationError):
        RunRequest(dataset="screen", again=["convert"])
    with pytest.raises(ValidationError):
        RunRequest(dataset="screen", scope={"nodes": [{"path": "plate.zarr/A/1"}]})


def test_a_scan_request_names_scans_and_a_scan_result_is_a_diff_of_the_list():
    ScanRequest(dataset="screen", scans=["convert_init"])
    with pytest.raises(ValidationError):
        ScanRequest(dataset="screen", scans=[])
    with pytest.raises(ValidationError):
        ScanRequest(dataset="screen")
    unit = {"path": "screen.zarr/B3", "id": "unit/0"}
    result = ScanResult(scan="convert_init", new=[unit], same=369, not_seen=[unit])
    assert result.changed == ()
    # The nodes that are the same are a number, and the other groups name nodes.
    with pytest.raises(ValidationError):
        ScanResult(scan="convert_init", same=[unit])
    with pytest.raises(ValidationError):
        ScanResult(scan="convert_init", new=1, same=0)


def test_the_provenance_of_a_probe_names_its_scan_and_no_node():
    task = TaskRef(package="p", name="convert_init", version="1")
    probe = {"scheme": 1, "scan": "convert_init", "task": task.model_dump(), "parameters": {}}
    ProbeProvenance.model_validate(probe)
    with pytest.raises(ValidationError):
        ProbeProvenance.model_validate({**probe, "primary": {"name": "dataset", "node": HASH}})
    with pytest.raises(ValidationError):
        JobProvenance.model_validate(probe)
    # A job line and a node record hold the provenance of a job or of a probe.
    mark = {"run": str(uuid4()), "job": str(uuid4())}
    line = {"line": "job", "hash": HASH, "job_mark": mark, "provenance": probe, "nodes": []}
    assert isinstance(LedgerLine.model_validate(line).root.provenance, ProbeProvenance)
    record = NodeRecord(
        path="screen.zarr/B3",
        id="unit/0",
        type="auxiliary",
        name="0",
        hash=HASH,
        output="unit",
        value={"files": "/raw/screen/B3_f0"},
        provenance=probe,
        job_mark=mark,
    )
    assert record.provenance.scan == "convert_init"


def test_a_node_record_has_a_state_and_the_mark_foreign():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    made = {
        "hash": HASH,
        "output": "table",
        "provenance": JobProvenance(scheme=1, task=task, parameters={}, primary=primary),
        "job_mark": JobMark(run=uuid4(), job=uuid4()),
    }
    record = NodeRecord(path="a/tables/t", type="table", name="t", **made)
    assert (record.state, record.foreign) == ("data", False)
    NodeRecord(path="a/tables/t", type="table", name="t", state="no_data", foreign=True, **made)
    # A node record is never gone, and the field buried is gone.
    for field in [{"state": "gone"}, {"buried": True}]:
        with pytest.raises(ValidationError):
            NodeRecord(path="a/tables/t", type="table", name="t", **field, **made)
    # The dataset and an auxiliary node always have the state data.
    with pytest.raises(ValidationError, match="always has its data"):
        NodeRecord(path=".", type="collection", name="dataset", hash=HASH, state="no_data")
    unit = {"path": "a", "id": "unit/0", "type": "auxiliary", "name": "0", "value": {}}
    for field in [{"state": "no_data"}, {"foreign": True}]:
        with pytest.raises(ValidationError, match="always has the state data"):
            NodeRecord(**unit, **field, **made)


PREDICTED = {
    "type": "multiscale",
    "role": "label",
    "name": "0_nuclei",
    "path": "plate/A1/0_nuclei.zarr",
    "parent": {"path": "plate/A1"},
    "hash": HASH,
}


def test_the_input_of_each_system_task_holds_the_dataset_record():
    dataset = {"name": "screen", "folder": "/data/screen", "ome_zarr_version": "1.0"}
    segment = {
        **JOB,
        "step": "segment",
        "primary": {"name": "image", "node": {"path": "a", "hash": HASH}},
    }
    probe = {**JOB, "scan": "convert_init"}
    apply = ApplyInput(
        dataset=dataset,
        jobs=[{"job": segment, "outputs": {"label": PREDICTED}}, {"job": probe, "foreign": ["x"]}],
    )
    assert isinstance(apply.jobs[0].job, Job) and isinstance(apply.jobs[1].job, ProbeJob)
    # The apply receives no node record.
    with pytest.raises(ValidationError):
        ApplyInput(dataset=dataset, jobs=[], records=[])
    DeleteInput(dataset=dataset, nodes=[{"path": "a"}, {"path": "b", "id": "unit/0"}])
    ClearInput(dataset=dataset, nodes=[{"path": "a"}])
    SyncInput(dataset=dataset)
    with pytest.raises(ValidationError):
        SyncInput(dataset=dataset, records=[])


def test_a_refusal_names_the_job_and_one_reason_of_a_closed_list():
    refusal = {"job": str(uuid4()), "node": {"path": "a"}, "text": "a node exists at a"}
    reasons = ["not_exact", "path_exists", "foreign_absent", "foreign_hash", "no_parent"]
    for reason in [*reasons, "not_valid"]:
        Refusal(**refusal, reason=reason)
    with pytest.raises(ValidationError):
        Refusal(**refusal, reason="the folder is wrong")
    # A refusal names no step and no primary node: a probe has none.
    with pytest.raises(ValidationError):
        Refusal(**refusal, reason="not_exact", step="segment")
    result = ApplyResult(records=[], refused=[{**refusal, "reason": "path_exists"}])
    assert result.jobs == () and result.scans == ()


def test_the_results_of_the_delete_the_clear_and_the_sync():
    result = DeleteResult(removed=[{"path": "a"}, {"path": "a", "id": "unit/0"}], job_hashes=[HASH])
    assert result.job_hashes == (HASH,)
    with pytest.raises(ValidationError):
        DeleteResult(removed=[], kept=[])
    ClearResult(cleared=[{"path": "a"}])
    mark = {"run": str(uuid4()), "job": str(uuid4())}
    scan = {"scheme": 1, "scan": "convert_init", "parameters": {}}
    scan["task"] = {"package": "p", "name": "convert_init", "version": "1"}
    probe = {"line": "job", "hash": HASH, "job_mark": mark, "provenance": scan, "nodes": [HASH]}
    sync = SyncResult(records=[], scans=[{"scan": "convert_init", "probe": probe, "nodes": [HASH]}])
    assert sync.jobs == () and sync.scans[0].probe.provenance.scan == "convert_init"


JOB = {
    "run": str(uuid4()),
    "job": str(uuid4()),
    "hash": HASH,
    "ome_zarr_version": "1.0",
    "dataset_folder": "/data/screen",
    "command": "segment",
    "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
    "parameters": {},
}


def test_a_plan_holds_the_jobs_of_every_step_and_names_no_step():
    segment = {
        **JOB,
        "step": "segment",
        "primary": {"name": "image", "node": {"path": "a", "hash": HASH}},
    }
    measure = {
        **JOB,
        "step": "measure",
        "primary": {"name": "image", "node": {"path": "b", "hash": HASH}},
    }
    state = {"jobs": 1, "exist": 0, "waiting": 0, "blocked": 0, "refused": 0, "closed": False}
    plan = Plan(
        deletes=[{"path": "c"}],
        jobs=[segment, measure],
        blocked=[{"step": "measure", "primary": {"path": "d"}, "text": "label gets no node"}],
        steps=[{"step": "segment", **state}, {"step": "measure", **state, "blocked": 1}],
    )
    assert [job.step for job in plan.jobs] == ["segment", "measure"]
    # A job has its hash, and a candidate with no job names its step.
    with pytest.raises(ValidationError):
        Job(**{key: value for key, value in segment.items() if key != "hash"})
    # A node of a job has its hash, and an auxiliary node has its value.
    with pytest.raises(ValidationError):
        Job(**{**segment, "primary": {"name": "image", "node": {"path": "a"}}})
    unit = {"path": "b", "id": "unit/0", "hash": HASH, "value": {"files": "/raw/b"}}
    assert Job(**{**segment, "primary": {"name": "unit", "node": unit}}).primary.node.value
    with pytest.raises(ValidationError):
        Plan(blocked=[{"primary": {"path": "d"}, "text": "label gets no node"}])
    assert plan.clears == ()
    Plan(clears=[{"path": "plate/A1/0_raw.zarr"}])
    # The old fields of a plan for one step are gone.
    for field in ["step", "refills", "exist", "frozen"]:
        with pytest.raises(ValidationError):
            Plan(**{field: None})


def test_the_state_of_a_step_is_numbers_and_closed():
    state = {"jobs": 0, "exist": 382, "waiting": 2, "blocked": 0, "refused": 0, "closed": False}
    StepState(step="measure", **state)
    with pytest.raises(ValidationError):
        StepState(step="measure", **{**state, "waiting": -1})
    with pytest.raises(ValidationError):
        StepState(step="measure", **{key: value for key, value in state.items() if key != "closed"})


def test_a_preview_has_its_groups_at_the_top_and_no_frozen_job():
    preview = Preview(deleted=[{"path": "a"}], not_seen=[{"path": "b"}])
    assert preview.overwrite == () and preview.maybe_overwrite == ()
    with pytest.raises(ValidationError):
        Preview(frozen=[])
    with pytest.raises(ValidationError):
        Preview(scans=[])
    # A foreign node whose data a run removes has its own group.
    assert Preview(foreign=[{"path": "a/labels/by_hand"}]).foreign[0].path == "a/labels/by_hand"
    with pytest.raises(ValidationError):
        Preview(buried=[])


def test_the_counts_of_a_step_hold_the_run_and_the_last_plan():
    counts = {"done": 382, "failed": 2, "refused_changesets": 0}
    state = {"exist": 382, "waiting": 0, "blocked": 0, "refused": 0, "closed": False}
    StepCounts(step="segment", **counts, **state)
    for field in ["deleted", "refilled", "frozen"]:
        with pytest.raises(ValidationError):
            StepCounts(step="segment", **counts, **state, **{field: 0})


def test_the_job_of_a_probe_names_a_scan_and_no_step_and_no_node():
    probe = ProbeJob(**JOB, scan="convert_init")
    assert probe.scan == "convert_init"
    with pytest.raises(ValidationError):
        ProbeJob(**JOB, scan="convert_init", step="convert")
    with pytest.raises(ValidationError):
        ProbeJob(**JOB, scan="convert_init", primary={"name": "image", "node": {"path": "a"}})
    with pytest.raises(ValidationError):
        ProbeJob(**JOB)


def test_a_probe_record_holds_a_copy_of_the_scan_and_the_scan_result():
    scan = {"id": "convert_init", "task": JOB["task"], "parameters": {"raw_path": "/raw"}}
    record = {"run": JOB["run"], "job": JOB["job"], "hash": HASH, "dataset": "screen", "scan": scan}
    # A probe that is not applied has no scan result.
    assert ProbeRecord(**record, state="running").result is None
    done = ProbeRecord(
        **record, state="applied", result={"scan": "convert_init", "same": 370}
    )
    assert done.result.same == 370 and done.scan.parameters == {"raw_path": "/raw"}
    # A job record of a run has a step and a primary node, and also the hash.
    with pytest.raises(ValidationError):
        JobRecord(**record, state="running")
    job = {key: value for key, value in record.items() if key not in ("dataset", "scan")}
    JobRecord(**job, step="segment", primary={"path": "a"}, state="running")
    # Until its apply, a job record holds the entry of the apply input for its job.
    to_apply = {
        "job": {
            **JOB,
            "step": "segment",
            "primary": {"name": "image", "node": {"path": "a", "hash": HASH}},
        }
    }
    waits = JobRecord(**job, step="segment", primary={"path": "a"}, state="done", to_apply=to_apply)
    assert waits.to_apply.outputs == {} and waits.state == "done"
    # ``applied`` is a state of a record. It is no field, and no state of a job update.
    with pytest.raises(ValidationError):
        JobRecord(**job, step="segment", primary={"path": "a"}, state="done", applied=True)
    with pytest.raises(ValidationError):
        JobUpdate(job=JOB["job"], state="applied")
    with pytest.raises(ValidationError):
        ProbeRecord(**record, state="done", to_apply=to_apply)


def test_a_ledger_line_is_a_job_a_node_or_a_state():
    task = TaskRef(package="p", name="t", version="1")
    primary = PrimaryHash(name="image", node=HASH)
    job = {
        "line": "job",
        "hash": HASH,
        "job_mark": {"run": str(uuid4()), "job": str(uuid4())},
        "provenance": JobProvenance(
            scheme=1, task=task, parameters={}, primary=primary
        ).model_dump(),
        "nodes": [HASH],
    }
    node = {
        "line": "node",
        "hash": HASH,
        "state": "data",
        "job_hash": HASH,
        "output": "label",
        "path": "plate/A1/0_nuclei.zarr",
        "type": "multiscale",
        "name": "0_nuclei",
        "parent": {"path": "plate/A1"},
    }
    state = {"line": "state", "hash": HASH, "state": "gone"}
    # The field ``line`` selects the model.
    assert isinstance(LedgerLine.model_validate(job).root, JobLine)
    assert isinstance(LedgerLine.model_validate(node).root, NodeLine)
    assert isinstance(LedgerLine.model_validate(state).root, StateLine)
    with pytest.raises(ValidationError):
        LedgerLine.model_validate({**state, "line": "entry"})
    # The provenance is in the job line only.
    with pytest.raises(ValidationError):
        LedgerLine.model_validate({**node, "provenance": job["provenance"]})
    # An entry starts with a node line, so a node line is never gone.
    NodeLine(**{**node, "state": "no_data"})
    with pytest.raises(ValidationError, match="'data' or 'no_data'"):
        NodeLine(**{**node, "state": "gone"})
    # An auxiliary node has a value, and always has the state data.
    unit = {**node, "path": "plate/A1", "id": "unit/A1_0", "type": "auxiliary", "name": "A1_0"}
    NodeLine(**unit, value={"raw": "/raw/A1_0.tif"})
    with pytest.raises(ValidationError, match="has a value"):
        NodeLine(**unit)
    with pytest.raises(ValidationError, match="has a value"):
        NodeLine(**node, value={"t": 0})
    with pytest.raises(ValidationError, match="always has the state data"):
        NodeLine(**{**unit, "state": "no_data"}, value={"raw": "/raw/A1_0.tif"})


def test_a_stored_delete_holds_the_nodes_of_a_delete_or_of_a_clear():
    stored = StoredDelete(dataset="screen", nodes=[{"path": "a"}], system_task="delete")
    assert stored.run is None
    StoredDelete(dataset="screen", nodes=[{"path": "a"}], system_task="clear")
    # The stored delete names its system task, and only the delete or the clear.
    for wrong in [{}, {"system_task": "sync"}, {"clear": True}]:
        with pytest.raises(ValidationError):
            StoredDelete(dataset="screen", nodes=[{"path": "a"}], **wrong)
