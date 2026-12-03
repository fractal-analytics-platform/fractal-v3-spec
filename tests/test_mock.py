"""The mock runs from start to end, for OME-Zarr 0.5 and 1.x, and every
document that it writes follows its model."""

import json
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.changeset.v0x import FractalBlock0x, JobResult0x, TaskOutput0x
from fractal_spec.models.changeset.v1x import (
    JobMarkTrait1x,
    JobResult1x,
    ProvenanceTrait1x,
    TaskOutput1x,
)
from fractal_spec.models.delete.common import DeleteResult, Kept
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.node.v0x import DatasetDocument0x
from fractal_spec.models.node.v1x import (
    FRACTAL_EXTENSION_1X,
    CollectionDocument1x,
    FractalTrait1x,
    NodeDocument1x,
)
from fractal_spec.models.run.db import RunRecord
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
from fractal_spec.models.workflow.common import Workflow
from mock.framework import harness_05, harness_1x
from mock.framework.job import InvalidJob, make_job
from mock.framework.plan import make_plan
from mock.framework.preview import make_preview
from mock.witnesses import (
    apply_05,
    apply_1x,
    changeset_05,
    changeset_1x,
    delete_05,
    delete_1x,
    node_05,
    node_1x,
    rounds,
    run_05,
    run_1x,
    run_records_05,
    run_records_1x,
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
RUN = {"0.5": run_05, "1.0": run_1x}
RUN_RECORDS = {"0.5": run_records_05, "1.0": run_records_1x}
SELECTION = {"0.5": selection_05, "1.0": selection_1x}
WELL = {"0.5": "plate.zarr/A/1", "1.0": "plate/A1"}
HARNESS = {"0.5": harness_05, "1.0": harness_1x}
SEGMENT = {"0.5": run_05.SEGMENT, "1.0": run_1x.SEGMENT}

IMAGE = {"0.5": "plate.zarr/A/1/0", "1.0": "plate/A1/0.zarr"}
INSIDE = {"0.5": "plate.zarr/A/1/0", "1.0": "plate/A1"}  # what holds the new label
LABEL = {"0.5": "plate.zarr/A/1/0/labels/nuclei", "1.0": "plate/A1/0_nuclei.zarr"}
SECOND_IMAGE = {"0.5": "plate.zarr/A/1/1", "1.0": "plate/A1/1.zarr"}
SECOND_LABEL = {"0.5": "plate.zarr/A/1/1/labels/nuclei", "1.0": "plate/A1/1_nuclei.zarr"}


# The harness, the loop, the selection and the preview of the mock still follow the
# engine by steps. A test that needs them is switched off until the mock follows, in
# stage 9 of the roadmap. The plan in rounds has its tests at the end of this file.
OLD_LOOP = (
    "the loop, the selection and the preview of the mock follow the plan in rounds in stage 9"
)
STAGE_9 = "the harness of the mock follows the hash in stage 9 of the roadmap"
NO_AGAIN = "the harness of the mock reads the field again of a job until stage 9 of the roadmap"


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
    assert all(record.provenance.task.name == "convert" for record in first[1:])
    assert all(record.provenance.primary.node == first[0].hash for record in first[1:])
    assert len({record.hash for record in first}) == len(first)
    assert (here.folder, there.folder) == (str(tmp_path / "here"), str(tmp_path / "there"))


# --- task ----------------------------------------------------------------------


@pytest.mark.skip(reason=NO_AGAIN)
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


@pytest.mark.skip(reason=NO_AGAIN)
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
        # The mock declares no output yet, so the definition says nothing about them.
        other_outputs=True,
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


@pytest.mark.skip(reason=STAGE_9)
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


@pytest.mark.skip(reason=STAGE_9)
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


@pytest.mark.skip(reason=STAGE_9)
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


@pytest.mark.skip(reason=STAGE_9)
@pytest.mark.parametrize("version", VERSIONS)
def test_apply_the_node_record_has_the_provenance_of_the_job(tmp_path, version):
    _, _, result = APPLY[version].run(str(tmp_path))
    (record,) = result.records
    assert record.provenance.primary == PrimaryNode(name="image", node=NodeRef(path=IMAGE[version]))
    assert record.provenance.task.name == "segment"
    run, job = str(record.job_mark.run), str(record.job_mark.job)
    place = tmp_path / "dataset/fractal/job-results" / run / f"{job}.json"
    assert read(place)["job_mark"] == {"run": run, "job": job}


@pytest.mark.skip(reason=STAGE_9)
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


@pytest.mark.skip(reason=STAGE_9)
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


@pytest.mark.skip(reason=STAGE_9)
@pytest.mark.parametrize("version", VERSIONS)
def test_delete_a_kept_mark_on_disk_stops_the_delete(tmp_path, version):
    _, label, (first, _, _) = DELETE[version].run(str(tmp_path))
    assert first.removed == ()
    (kept,) = first.kept
    assert (kept.node, kept.kept.reason) == (NodeRef(path=label.path), "corrected by hand")
    # A delete that starts again can find a kept mark and nodes that no longer exist.
    DeleteResult(removed=[kept.node], kept=[kept])


@pytest.mark.skip(reason=STAGE_9)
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


@pytest.mark.skip(reason=OLD_LOOP)
@pytest.mark.parametrize("version", VERSIONS)
def test_selection_the_same_step_finds_its_nodes_in_both_versions(tmp_path, version):
    assert selection_05.STEP == selection_1x.STEP
    ((nodes, parameters),), blocked, refused = SELECTION[version].run(str(tmp_path))
    assert nodes["image"].path == IMAGE[version]
    assert nodes["label"].path == LABEL[version]
    assert nodes["well"].path == WELL[version]
    assert [label.path for label in nodes["labels"]] == [LABEL[version]]
    assert nodes["reference"] is None
    assert nodes["label_again"].path == LABEL[version]
    # Two blocked candidates, the images with no label. Two refused ones, the plate and the well.
    assert len(blocked) == 2
    assert all(reason.startswith("label gets no node for") for _, reason in blocked)
    assert len(refused) == 2
    assert all("the selection gives the" in reason for _, reason in refused)
    # The job takes the parameters of the step.
    assert parameters == {}


# --- run -----------------------------------------------------------------------


@pytest.mark.skip(reason=OLD_LOOP)
@pytest.mark.parametrize("version", VERSIONS)
def test_run_a_later_run_makes_only_what_is_absent(tmp_path, version):
    runs, _, _ = RUN[version].run(str(tmp_path))
    assert [run.state for run in runs] == ["complete", "complete", "complete"]
    first, second, third = [run.counts for run in runs]
    # Run 1: the nodes of convert exist, and segment creates three labels.
    assert [(c.step, c.done, c.exist) for c in first] == [("convert", 0, 1), ("segment", 3, 0)]
    # Run 2: the same workflow creates no job.
    assert [(c.done, c.exist, c.deleted) for c in second] == [(0, 1, 0), (0, 3, 0)]
    # Run 3: a changed parameter deletes the three labels and creates them again.
    assert [(c.done, c.exist, c.deleted) for c in third] == [(0, 1, 0), (3, 0, 3)]
    made = sorted(file.parent.name for file in (tmp_path / "dataset").rglob("*cells*/zarr.json"))
    assert len(made) == 3
    assert not list((tmp_path / "dataset").rglob("*nuclei*/zarr.json"))


@pytest.mark.skip(reason=STAGE_9)
@pytest.mark.parametrize("version", VERSIONS)
def test_changeset_a_task_does_not_write_over_a_listed_node(tmp_path, version):
    # The apply witness leaves one listed label. The same job runs again outside
    # a run: the task reads the list, finds the label, and ends with an error.
    dataset, _, applied = APPLY[version].run(str(tmp_path))
    (label,) = applied.records
    before = (Path(dataset.folder) / label.path / "zarr.json").read_text()
    harness = HARNESS[version]
    job = Job(
        run=uuid4(),
        job=uuid4(),
        ome_zarr_version=version,
        dataset=dataset.folder,
        command=SEGMENT[version].command,
        **label.provenance.model_dump(),
    )
    with pytest.raises(harness.TaskFailed):
        harness.run_job(job, str(tmp_path / "work"))
    assert (Path(dataset.folder) / label.path / "zarr.json").read_text() == before


@pytest.mark.skip(reason=OLD_LOOP)
def test_run_the_delete_follows_the_records(tmp_path):
    dataset, records = node_05.build(str(tmp_path / "dataset"))
    image = records[3]
    made_from = {"primary": {"name": "image", "node": {"path": image.path}}, "secondary": {}}
    task = {"package": "example-tasks", "name": "segment", "version": "1.0.0"}
    label = NodeRecord(
        path=f"{image.path}/labels/nuclei",
        type="label",
        name="nuclei",
        parent=NodeRef(path=image.path),
        provenance={"step": "segment", "task": task, "parameters": {}, **made_from},
        job_mark=JobMark(run=uuid4(), job=uuid4()),
    )
    # A table that a later step created from the label.
    table = label.model_copy(
        update={
            "path": f"{image.path}/tables/nuclei",
            "type": "table",
            "provenance": label.provenance.model_copy(
                update={
                    "step": "measure",
                    "primary": PrimaryNode(name="label", node=NodeRef(path=label.path)),
                }
            ),
        }
    )
    records = [*records, label, table]
    workflow = Workflow.model_validate(run_05.WORKFLOW)

    # The workflow has no step measure. The plan before the first step deletes
    # the table, and not the label.
    before = make_plan(workflow, None, None, uuid4(), dataset, records)
    assert before.deletes == (NodeRef(path=table.path),)

    # The label has other parameters than the step requires. The plan of
    # segment deletes the label, and the table that a job created from it.
    plan = make_plan(workflow, workflow.steps[1], run_05.SEGMENT, uuid4(), dataset, records)
    assert plan.deletes == (NodeRef(path=label.path), NodeRef(path=table.path))
    assert len(plan.jobs) == 3

    # The preview says the same before a run. The job of the label runs again.
    # The table has no job after its delete.
    preview = make_preview(workflow, run_05.DEFINITIONS, dataset, records)
    assert preview.deleted == (NodeRef(path=table.path),)
    assert preview.overwrite == (NodeRef(path=label.path),)


@pytest.mark.skip(reason=OLD_LOOP)
def test_run_the_preview_names_the_maybe_overwrite(tmp_path):
    dataset, records = node_05.build(str(tmp_path / "dataset"))
    steps = [*run_05.WORKFLOW["steps"], selection_05.STEP]
    workflow = Workflow.model_validate({"steps": steps})
    definitions = {**run_05.DEFINITIONS, "measure": selection_05.DEFINITION}

    # The label of the first image, with the provenance that the workflow
    # requires. The other two images have no label: their jobs failed.
    plan = make_plan(workflow, workflow.steps[1], run_05.SEGMENT, uuid4(), dataset, records)
    job = plan.jobs[0]
    image = job.primary.node
    label = NodeRecord(
        path=f"{image.path}/labels/nuclei",
        type="label",
        name="nuclei",
        parent=image,
        provenance=Provenance(**job.model_dump(include=set(Provenance.model_fields))),
        job_mark=JobMark(run=uuid4(), job=uuid4()),
    )
    records = [*records, label]

    # The table that measure created for the first image. The node argument
    # ``labels`` takes every label under the well: one label today.
    plan = make_plan(workflow, workflow.steps[2], definitions["measure"], uuid4(), dataset, records)
    (job,) = plan.jobs
    table = label.model_copy(
        update={
            "path": f"{image.path}/tables/nuclei",
            "type": "table",
            "provenance": Provenance(**job.model_dump(include=set(Provenance.model_fields))),
        }
    )
    records = [*records, table]

    # A run creates the two absent labels. Then ``labels`` selects three labels,
    # and the table is no longer current. The preview cannot know which labels
    # appear, so the table is a maybe overwrite.
    preview = make_preview(workflow, definitions, dataset, records)
    assert preview.maybe_overwrite == (NodeRef(path=table.path),)

    # A kept table is in no group: the run does not delete it.
    kept = table.model_copy(update={"kept": Kept(reason="checked by hand")})
    preview = make_preview(workflow, definitions, dataset, [*records[:-1], kept])
    assert preview.maybe_overwrite == ()


@pytest.mark.skip(reason=OLD_LOOP)
@pytest.mark.parametrize("version", VERSIONS)
def test_run_records_a_run_that_stops_loses_no_job_and_no_delete(tmp_path, version):
    db, (first, second, third, fourth, fifth), refused = RUN_RECORDS[version].run(str(tmp_path))
    assert refused == "a run is active for the dataset"
    assert [run.state for run in db["runs"].values()] == [
        "stopped",
        "complete",
        "stopped",
        "complete",
        "complete",
    ]
    # Run 2 created no job: the apply read the three job results of run 1.
    assert (second.counts[1].done, second.counts[1].exist) == (0, 3)
    of_first = [job for job in db["jobs"].values() if job.run == first.run]
    assert [(job.state, job.applied) for job in of_first] == [("done", True)] * 3
    # Run 4 finished the stored delete of run 3, then created the three labels again.
    assert db["delete"] is None
    assert (fourth.counts[1].done, fourth.counts[1].exist) == (3, 0)
    # A user deleted one label outside a run. Run 5 created only that label again.
    assert (fifth.counts[1].done, fifth.counts[1].exist) == (1, 2)
    labels = [record for record in db["nodes"] if record.fractal.role == "label"]
    assert sorted(str(record.job_mark.run) for record in labels) == sorted(
        [str(fourth.run)] * 2 + [str(fifth.run)]
    )
    for record in [first, second, third, fourth, fifth]:
        assert RunRecord.model_validate_json(record.model_dump_json()) == record
    # The loop writes the end of a run, and the two times of each job.
    assert fourth.ended is not None and fourth.ended >= fourth.started
    assert all(job.started and job.ended for job in db["jobs"].values())


# --- the plan in rounds ----------------------------------------------------------


def test_rounds_a_failed_job_keeps_its_step_open_and_later_jobs_wait():
    first, second, third, _ = rounds.run()
    segment, measure, well_table = first["counts"]
    # Run 1: one job of segment fails. The other jobs of segment and of measure run.
    assert first["state"] == "incomplete"
    assert (segment.done, segment.failed, segment.closed) == (2, 1, False)
    assert (measure.done, measure.waiting, measure.closed) == (2, 1, False)
    # The mock waits for the closed step before a job that takes a list.
    assert (well_table.done, well_table.waiting) == (0, 2)
    # Run 2: the failed job runs again, and then the jobs that waited.
    assert second["state"] == "complete"
    assert [(c.step, c.done) for c in second["counts"]] == [
        ("segment", 1),
        ("measure", 1),
        ("well_table", 2),
    ]
    # After a complete run, a second run starts no job and deletes no node.
    assert third["state"] == "complete"
    assert third["started"] == [] and third["deleted"] == [] and third["created"] == []


def test_rounds_a_run_deletes_no_node_that_the_same_run_created():
    runs = rounds.run()
    for run in runs:
        gone = {record.hash for record in run["deleted"]}
        assert not gone & {record.hash for record in run["created"]}
        # The loop starts a job with one hash only one time in a run.
        assert len(run["started"]) == len(set(run["started"]))
    # Run 4: a new parameter of segment. The run deletes the three labels, the
    # three tables of measure and the two tables of well_table, and creates them again.
    fourth = runs[3]
    assert fourth["state"] == "complete"
    assert len(fourth["deleted"]) == 8 and len(fourth["created"]) == 8
    assert sorted(record.path for record in fourth["deleted"] if "nuclei" in record.path) == [
        "A1/0.zarr/nuclei.zarr",
        "A1/1.zarr/nuclei.zarr",
        "B3/0.zarr/nuclei.zarr",
    ]


def test_rounds_the_plan_refuses_a_job_with_wrong_parameters():
    wrong = json.loads(json.dumps(rounds.WORKFLOW))
    wrong["steps"][0]["parameters"] = {"label_name": 3}
    workflow = Workflow.model_validate(wrong)
    dataset = DatasetRecord(name="screen", folder="/data/screen", ome_zarr_version="1.0")
    image = NodeRecord(
        path="A1/0.zarr",
        type="multiscale",
        name="0",
        parent=NodeRef(path="."),
        fractal={"role": "image"},
        hash="0" * 64,
        provenance={
            "scheme": 1,
            "scan": "import",
            "task": wrong["scans"][0]["task"],
            "parameters": {},
        },
        job_mark=JobMark(run=uuid4(), job=uuid4()),
    )
    root = NodeRecord(path=".", type="collection", name="screen", hash="1" * 64)
    plan = make_plan(workflow, rounds.DEFINITIONS, uuid4(), dataset, [root, image], set())
    assert plan.jobs == ()
    (refused,) = plan.refused
    assert refused.step == "segment"
    assert refused.reason == "the parameters of segment: 3 is not of type 'string'"
    # A refused candidate does not keep its step open. The later step is blocked.
    segment, measure, _ = plan.steps
    assert (segment.refused, segment.closed) == (1, True)
    assert (measure.blocked, measure.closed) == (1, True)
