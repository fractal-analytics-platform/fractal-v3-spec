"""The mock runs from start to end, for OME-Zarr 0.5 and 1.x, and every
document that it writes follows its model."""

import json
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from fractal_spec.models.changeset.v0x import FractalBlock0x, JobResult0x, TaskOutput0x
from fractal_spec.models.changeset.v1x import (
    JobMarkTrait1x,
    JobResult1x,
    ProvenanceTrait1x,
    TaskOutput1x,
)
from fractal_spec.models.delete.common import DeleteResult
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.v0x import DatasetDocument0x
from fractal_spec.models.node.v1x import (
    FRACTAL_EXTENSION_1X,
    CollectionDocument1x,
    FractalTrait1x,
    NodeDocument1x,
)
from fractal_spec.models.task.common import (
    Accepts,
    Job,
    PrimaryArgument,
    PrimaryNode,
    SecondaryArgument,
    TaskDefinition,
    TaskInput,
    TaskRef,
)
from mock.framework.job import InvalidJob, make_job
from mock.witnesses import (
    apply_05,
    apply_1x,
    changeset_05,
    changeset_1x,
    delete_05,
    delete_1x,
    node_05,
    node_1x,
    selection_05,
    selection_1x,
    task_05,
    task_1x,
)

VERSIONS = ["0.5", "1.0"]
NODE = {"0.5": node_05, "1.0": node_1x}
TASK = {"0.5": task_05, "1.0": task_1x}
CHANGESET = {"0.5": changeset_05, "1.0": changeset_1x}
APPLY = {"0.5": apply_05, "1.0": apply_1x}
DELETE = {"0.5": delete_05, "1.0": delete_1x}
SELECTION = {"0.5": selection_05, "1.0": selection_1x}
WELL = {"0.5": "plate.zarr/A/1", "1.0": "plate/A1"}

IMAGE = {"0.5": "plate.zarr/A/1/0", "1.0": "plate/A1/0.zarr"}
INSIDE = {"0.5": "plate.zarr/A/1/0", "1.0": "plate/A1"}  # what holds the new label
LABEL = {"0.5": "plate.zarr/A/1/0/labels/nuclei", "1.0": "plate/A1/0_nuclei.zarr"}
SECOND_IMAGE = {"0.5": "plate.zarr/A/1/1", "1.0": "plate/A1/1.zarr"}
SECOND_LABEL = {"0.5": "plate.zarr/A/1/1/labels/nuclei", "1.0": "plate/A1/1_nuclei.zarr"}


def read(file: Path) -> dict:
    return json.loads(file.read_text())


# --- node ----------------------------------------------------------------------


def test_node_05_the_dataset_document_and_one_node_for_each_folder(tmp_path):
    _, records = node_05.build(str(tmp_path / "dataset"))
    document = read(tmp_path / "dataset" / "fractal_dataset.json")
    listed = DatasetDocument0x.model_validate(document).fractal.nodes
    assert [entry.name for entry in listed] == ["plate"]
    assert len({record.path for record in records}) == len(records) == 6
    assert [record.type for record in records] == ["collection", "plate", "well", *["image"] * 3]
    assert all(record.type == record.fractal.role for record in records[1:])


def test_node_1x_every_collection_follows_the_model(tmp_path):
    node_1x.build(str(tmp_path / "dataset"))
    dataset = tmp_path / "dataset"
    for folder, listed in [("", ["plate"]), ("plate", ["A1"]), ("plate/A1", ["0", "1", "2"])]:
        document = CollectionDocument1x.model_validate(read(dataset / folder / "collection.json"))
        assert [entry.name for entry in document.ome.nodes] == listed
    well = read(dataset / "plate/A1/collection.json")["ome"]
    assert [trait["type"] for trait in well["traits"]] == [
        "well",
        "https://fractal.design/v3/trait",
        "https://fractal.design/v3/provenance",
        "https://fractal.design/v3/job-mark",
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
    assert first[0].provenance is None
    assert all(record.provenance.step == "convert" for record in first[1:])
    assert (here.folder, there.folder) == (str(tmp_path / "here"), str(tmp_path / "there"))


# --- task ----------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_task_the_harness_runs_the_command_with_a_task_input(tmp_path, version):
    done, _ = TASK[version].run(str(tmp_path))
    (job, with_well, printed), (_, without_well, printed_2) = done
    assert Job.model_validate_json(job.model_dump_json()) == job
    assert job.primary == PrimaryNode(name="image", node=NodeRef(path=IMAGE[version]))

    image = TaskInput.model_validate(with_well).primary.node
    assert image.absolute_path == f"{tmp_path}/dataset/{IMAGE[version]}"
    assert printed == f"image 0 is OME-Zarr {version}, in a well"

    assert without_well["secondary"]["well"] is None
    assert without_well["parameters"] == {"word": "picture"}
    assert printed_2 == f"picture 0 is OME-Zarr {version}, no well given"


@pytest.mark.parametrize("version", VERSIONS)
def test_task_a_job_that_the_definition_does_not_allow_is_refused(tmp_path, version):
    _, reasons = TASK[version].run(str(tmp_path))
    accepted, given = ("image", "well") if version == "0.5" else ("multiscale", "collection")
    assert reasons == [
        "describe needs a node for image",
        f"image accepts a {accepted}, not a {given}",
        "describe has no node argument plate",
    ]


def test_task_a_node_argument_that_takes_many_nodes_gets_a_sorted_list(tmp_path):
    dataset, records = node_05.build(str(tmp_path / "dataset"))
    plate, well, image = records[1:4]
    arguments = {
        "wells": SecondaryArgument(accepts=Accepts(type="well"), many=True),
        "image": SecondaryArgument(accepts=Accepts(type="image"), optional=True),
    }
    definition = TaskDefinition(
        name="collect",
        command="collect",
        ome_zarr_version="0.5",
        primary=PrimaryArgument(name="plate", accepts=Accepts(type="plate")),
        secondary=arguments,
        parameters={},
    )
    task = TaskRef(package="example-tasks", name="collect", version="1.0.0")
    run_id = uuid4()
    other = well.model_copy(update={"path": "plate.zarr/A/0"})
    job = make_job(
        definition, task, run_id, "collect", dataset, {"plate": plate, "wells": [well, other]}
    )
    assert [node.path for node in job.secondary["wells"]] == ["plate.zarr/A/0", "plate.zarr/A/1"]
    assert Job.model_validate_json(job.model_dump_json()) == job
    with pytest.raises(InvalidJob, match="takes one node, not 2"):
        make_job(
            definition,
            task,
            run_id,
            "collect",
            dataset,
            {"plate": plate, "wells": [well], "image": [image, image]},
        )
    with pytest.raises(InvalidJob, match="needs a node for wells"):
        make_job(definition, task, run_id, "collect", dataset, {"plate": plate})


# --- changeset -----------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_changeset_the_task_returns_one_changeset_and_lists_nothing(tmp_path, version):
    result = CHANGESET[version].run(str(tmp_path))
    (change,) = result.changesets
    assert change.inside == NodeRef(path=INSIDE[version])
    assert (change.path if version == "0.5" else change.node.path) == LABEL[version]
    assert result.provenance.primary.name == "image"
    assert set(result.provenance.secondary) == (set() if version == "0.5" else {"container"})

    work = tmp_path / "work"
    output = TaskOutput0x if version == "0.5" else TaskOutput1x
    job = str(result.job_mark.job)
    assert output.model_validate(read(work / "jobs" / job / "output.json")).changesets == (change,)
    job_result = JobResult0x if version == "0.5" else JobResult1x
    dataset = tmp_path / "dataset"
    place = dataset / "fractal/job-results" / str(result.job_mark.run) / f"{job}.json"
    assert job_result.model_validate(read(place)) == result

    assert (dataset / LABEL[version] / "zarr.json").exists()
    if version == "0.5":
        assert not (dataset / IMAGE[version] / "labels" / "zarr.json").exists()
    else:
        well = read(dataset / INSIDE[version] / "collection.json")
        assert [entry["name"] for entry in well["ome"]["nodes"]] == ["0", "1", "2"]


@pytest.mark.parametrize("version", VERSIONS)
def test_changeset_the_harness_writes_the_provenance_on_the_new_node(tmp_path, version):
    result = CHANGESET[version].run(str(tmp_path))
    attributes = read(tmp_path / "dataset" / LABEL[version] / "zarr.json")["attributes"]
    if version == "0.5":
        block = FractalBlock0x.model_validate(attributes["fractal"])
        role, provenance, job_mark = block.role, block.provenance, block.job_mark
    else:
        label = NodeDocument1x.model_validate(attributes)
        assert label.ome.extensionManifest == (FRACTAL_EXTENSION_1X,)
        traits = attributes["ome"]["traits"]
        assert [trait["type"] for trait in traits] == [
            "labels",
            "https://fractal.design/v3/trait",
            "https://fractal.design/v3/provenance",
            "https://fractal.design/v3/job-mark",
        ]
        role = FractalTrait1x.model_validate(traits[1]).role
        provenance = ProvenanceTrait1x.model_validate(traits[2])
        job_mark = JobMarkTrait1x.model_validate(traits[3])
    assert role == "label"
    assert provenance.task == result.provenance.task
    assert provenance.step == result.provenance.step == "segment"
    assert provenance.primary == result.provenance.primary
    assert provenance.secondary == result.provenance.secondary
    assert (job_mark.run, job_mark.job) == (result.job_mark.run, result.job_mark.job)


# --- apply ---------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_the_new_node_is_listed_and_has_a_node_record(tmp_path, version):
    dataset, _, result = APPLY[version].run(str(tmp_path))
    if version == "0.5":
        labels = read(Path(dataset.folder) / IMAGE[version] / "labels" / "zarr.json")
        assert labels["attributes"]["ome"]["labels"] == ["nuclei"]
    else:
        well = CollectionDocument1x.model_validate(
            read(Path(dataset.folder) / INSIDE[version] / "collection.json")
        )
        assert [entry.name for entry in well.ome.nodes] == ["0", "1", "2", "nuclei"]

    (record,) = result.records
    assert (record.path, record.type, record.fractal.role) == (
        LABEL[version],
        "label" if version == "0.5" else "multiscale",
        "label",
    )
    assert record.parent == NodeRef(path=INSIDE[version])


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_the_node_record_has_the_provenance_of_the_job(tmp_path, version):
    _, _, result = APPLY[version].run(str(tmp_path))
    (record,) = result.records
    assert record.provenance.primary == PrimaryNode(name="image", node=NodeRef(path=IMAGE[version]))
    assert record.provenance.task.name == "segment"
    run, job = str(record.job_mark.run), str(record.job_mark.job)
    place = tmp_path / "dataset/fractal/job-results" / run / f"{job}.json"
    assert read(place)["job_mark"] == {"run": run, "job": job}


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_a_refused_changeset_and_a_failed_job_list_nothing(tmp_path, version):
    _, _, result = APPLY[version].run(str(tmp_path))
    (refusal,) = result.refused
    holder = "an image" if version == "0.5" else "a collection"
    assert (refusal.step, refusal.primary) == ("segment", NodeRef(path=SECOND_IMAGE[version]))
    assert refusal.reason == f"nowhere is not {holder} of the dataset"
    assert refusal.path == SECOND_LABEL[version]

    # The three jobs are of one run. Two of them have a job result, and the log
    # of the third has the error.
    (run,) = (tmp_path / "dataset/fractal/job-results").iterdir()
    assert len(list(run.glob("*.json"))) == 2
    logs = [file.read_text() for file in (tmp_path / "work/jobs").glob("*/log.txt")]
    assert len(logs) == 3
    assert sum("the task failed" in log for log in logs) == 1


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_a_second_apply_with_the_same_records_changes_nothing(tmp_path, version):
    dataset, records, first = APPLY[version].run(str(tmp_path))
    apply_step = {"0.5": apply_05.apply_step, "1.0": apply_1x.apply_step}[version]
    holder = Path(dataset.folder) / INSIDE[version]
    list_file = holder / "labels/zarr.json" if version == "0.5" else holder / "collection.json"
    before = list_file.read_text()

    (run,) = (Path(dataset.folder) / "fractal/job-results").iterdir()
    jobs = [UUID(file.stem) for file in run.glob("*.json")]
    second = apply_step(dataset, records, UUID(run.name), jobs)
    assert second == first
    assert list_file.read_text() == before


# --- delete --------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_delete_a_kept_mark_on_disk_stops_the_delete(tmp_path, version):
    _, label, (first, _, _) = DELETE[version].run(str(tmp_path))
    assert first.removed == ()
    (kept,) = first.kept
    assert (kept.node, kept.kept.reason) == (NodeRef(path=label.path), "corrected by hand")
    with pytest.raises(ValidationError, match="removes no node"):
        DeleteResult(removed=[kept.node], kept=[kept])


@pytest.mark.parametrize("version", VERSIONS)
def test_delete_the_node_leaves_its_list_and_its_folder(tmp_path, version):
    dataset, label, (_, second, third) = DELETE[version].run(str(tmp_path))
    assert second.removed == (NodeRef(path=LABEL[version]),)
    assert not (Path(dataset.folder) / label.path).exists()
    if version == "0.5":
        labels = read(Path(dataset.folder) / IMAGE[version] / "labels" / "zarr.json")
        assert labels["attributes"]["ome"]["labels"] == []
    else:
        well = read(Path(dataset.folder) / INSIDE[version] / "collection.json")
        assert [entry["name"] for entry in well["ome"]["nodes"]] == ["0", "1", "2"]
    assert third == second


# --- selection -----------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_selection_the_same_step_finds_its_nodes_in_both_versions(tmp_path, version):
    assert selection_05.STEP == selection_1x.STEP
    ((nodes, parameters),), blocked, refused, armed, skipped = SELECTION[version].run(str(tmp_path))
    assert nodes["image"].path == IMAGE[version]
    assert nodes["label"].path == LABEL[version]
    assert nodes["well"].path == WELL[version]
    assert [label.path for label in nodes["labels"]] == [LABEL[version]]
    assert nodes["reference"] is None
    assert nodes["label_again"].path == LABEL[version]
    # Two blocked jobs, for the images with no label. Two refused jobs, for the plate and the well.
    assert len(blocked) == 2
    assert all(reason.startswith("label gets no node for") for reason in blocked)
    assert len(refused) == 2
    assert all("the selection gives the" in reason for reason in refused)
    # With no arm, the job takes the parameters of the step. With two arms, the job of the
    # first image takes the parameters of the first arm, and the other two jobs are skipped.
    assert parameters == {}
    ((nodes, parameters),) = armed
    assert (nodes["image"].path, parameters) == (IMAGE[version], {"threshold": 0.2})
    assert len(skipped) == 2
    assert all(reason.startswith("a skip arm holds for") for reason in skipped)
