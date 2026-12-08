"""The mock runs from start to end, for OME-Zarr 0.5 and 1.x, and every
document that it writes follows its model."""

import hashlib
import json
from pathlib import Path
from uuid import uuid4

import pytest

from fractal_spec.models.changeset.common import JobMark
from fractal_spec.models.changeset.v0x import FractalBlock0x, JobResult0x, TaskOutput0x
from fractal_spec.models.changeset.v1x import (
    JobMarkTrait1x,
    JobResult1x,
    ProvenanceTrait1x,
    TaskOutput1x,
)
from fractal_spec.models.ledger.common import LedgerLine, StateLine
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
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
    SecondaryArgument,
    TaskDefinition,
    TaskInput,
    TaskRef,
)
from fractal_spec.models.workflow.common import Workflow
from mock.examples import (
    apply_05,
    apply_1x,
    changeset_05,
    changeset_1x,
    delete_05,
    delete_1x,
    node_05,
    node_1x,
    rounds,
    scan_05,
    scan_1x,
    task_05,
    task_1x,
)
from mock.framework import harness_05, harness_1x
from mock.framework.job import InvalidJob, make_job
from mock.framework.plan import make_plan

VERSIONS = ["0.5", "1.0"]
NODE = {"0.5": node_05, "1.0": node_1x}
TASK = {"0.5": task_05, "1.0": task_1x}
CHANGESET = {"0.5": changeset_05, "1.0": changeset_1x}
APPLY = {"0.5": apply_05, "1.0": apply_1x}
DELETE = {"0.5": delete_05, "1.0": delete_1x}
SCAN = {"0.5": scan_05, "1.0": scan_1x}
WELL = {"0.5": "plate.zarr/A/1", "1.0": "plate/A1"}
HARNESS = {"0.5": harness_05, "1.0": harness_1x}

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
        "https://fractal.example.org/v3/trait",
        "https://fractal.example.org/v3/provenance",
        "https://fractal.example.org/v3/job-mark",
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
    assert all(record.provenance.scan == "import" for record in first[1:])
    assert len({record.hash for record in first}) == len(first)
    assert (here.folder, there.folder) == (str(tmp_path / "here"), str(tmp_path / "there"))


# --- task ----------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_task_the_harness_runs_the_command_with_a_task_input(tmp_path, version):
    done, _ = TASK[version].run(str(tmp_path))
    (job, with_well, printed), (_, without_well, printed_2) = done
    assert Job.model_validate_json(job.model_dump_json()) == job
    assert (job.primary.name, job.primary.node.path) == ("image", IMAGE[version])
    # The task has no exact output, so the job names none.
    assert job.exact == ()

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
        other_outputs=False,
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
    assert change.parent == NodeRef(path=INSIDE[version])
    assert (change.path if version == "0.5" else change.node.path) == LABEL[version]
    assert change.output == "label"
    assert result.provenance.primary.name == "image"
    assert set(result.provenance.secondary) == (set() if version == "0.5" else {"container"})

    work = tmp_path / "work"
    output = TaskOutput0x if version == "0.5" else TaskOutput1x
    job = str(result.job_mark.job)
    assert output.model_validate(read(work / "jobs" / job / "output.json")).changesets == (change,)
    job_result = JobResult0x if version == "0.5" else JobResult1x
    dataset = tmp_path / "dataset"
    place = work / "results" / str(result.job_mark.run) / f"{job}.json"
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
        on_node = block
    else:
        label = NodeDocument1x.model_validate(attributes)
        assert label.ome.extensionManifest == (FRACTAL_EXTENSION_1X,)
        traits = attributes["ome"]["traits"]
        assert [trait["type"] for trait in traits] == [
            "labels",
            "https://fractal.example.org/v3/trait",
            "https://fractal.example.org/v3/provenance",
            "https://fractal.example.org/v3/job-mark",
        ]
        role = FractalTrait1x.model_validate(traits[1]).role
        on_node = ProvenanceTrait1x.model_validate(traits[2])
        provenance = on_node.provenance
        job_mark = JobMarkTrait1x.model_validate(traits[3])
    assert role == "label"
    assert provenance == result.provenance
    # The provenance holds the node reference of each node, beside its hash.
    assert provenance.primary.path == IMAGE[version]
    if version != "0.5":
        assert provenance.secondary["container"].path == INSIDE[version]
    # The hash of the job is the hash of the provenance without the path and the
    # id of each node. The hash of the node is the hash of the job, the output
    # and no path key: the output is exact.
    document = provenance.model_dump(mode="json")
    primary = document["primary"]
    document["primary"] = {"name": primary["name"], "node": primary["node"]}
    for name, used in document["secondary"].items():
        document["secondary"][name] = {"node": used["node"]}
    text = json.dumps(document, sort_keys=True, separators=(",", ":"))
    node = {"job": hashlib.sha256(text.encode()).hexdigest(), "output": "label", "key": None}
    text = json.dumps(node, sort_keys=True, separators=(",", ":"))
    assert (on_node.hash, on_node.output, on_node.key) == (
        hashlib.sha256(text.encode()).hexdigest(),
        "label",
        None,
    )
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
        assert [entry.name for entry in well.ome.nodes] == ["0", "1", "2", "0_nuclei"]

    (record,) = result.records
    assert (record.path, record.type, record.fractal.role) == (
        LABEL[version],
        "label" if version == "0.5" else "multiscale",
        "label",
    )
    assert record.parent == NodeRef(path=INSIDE[version])
    assert (record.output, record.key, record.state) == ("label", None, "data")


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_the_ledger_has_the_node_line_and_then_the_job_line(tmp_path, version):
    dataset, apply_input, result = APPLY[version].run(str(tmp_path))
    ledger = Path(dataset.folder) / "fractal" / "ledger.jsonl"
    node_line, job_line = [
        LedgerLine.model_validate_json(line).root for line in ledger.read_text().splitlines()
    ]
    (record,) = result.records
    job = apply_input.jobs[0].job
    # The node line holds what the node record holds, and names its job.
    assert (node_line.line, node_line.hash, node_line.job_hash) == ("node", record.hash, job.hash)
    assert (node_line.path, node_line.parent, node_line.state) == (
        record.path,
        record.parent,
        "data",
    )
    # The job line is the last write of the job. The apply result returns it.
    assert (job_line,) == result.jobs
    assert (job_line.hash, job_line.nodes) == (job.hash, (record.hash,))
    assert job_line.provenance == record.provenance
    assert job_line.job_mark == record.job_mark == JobMark(run=job.run, job=job.job)
    # The node of the apply is the node of the prediction.
    assert record.hash == apply_input.jobs[0].outputs["label"].hash


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_a_refused_changeset_and_a_failed_job_list_nothing(tmp_path, version):
    _, apply_input, result = APPLY[version].run(str(tmp_path))
    (refusal,) = result.refused
    assert refusal.job == apply_input.jobs[1].job.job
    assert (refusal.node, refusal.reason) == (NodeRef(path=SECOND_LABEL[version]), "not_exact")
    # A job with a refusal is not applied, and a failed job has no job result.
    assert len(result.jobs) == 1
    assert len(list((tmp_path / "work/results").glob("*/*.json"))) == 2
    logs = [file.read_text() for file in (tmp_path / "work/jobs").glob("*/log.txt")]
    assert len(logs) == 3
    assert sum("the task failed" in log for log in logs) == 1


@pytest.mark.parametrize("version", VERSIONS)
def test_apply_a_second_apply_with_the_same_input_changes_nothing(tmp_path, version):
    dataset, apply_input, first = APPLY[version].run(str(tmp_path))
    apply_jobs = {"0.5": apply_05.apply_jobs, "1.0": apply_1x.apply_jobs}[version]
    holder = Path(dataset.folder) / INSIDE[version]
    list_file = holder / "labels/zarr.json" if version == "0.5" else holder / "collection.json"
    ledger = Path(dataset.folder) / "fractal" / "ledger.jsonl"
    before = (list_file.read_text(), ledger.read_text())

    second = apply_jobs(apply_input, str(tmp_path / "work"))
    assert second == first
    assert (list_file.read_text(), ledger.read_text()) == before


@pytest.mark.parametrize("version", VERSIONS)
def test_changeset_a_task_does_not_write_over_a_listed_node(tmp_path, version):
    # The apply example leaves one listed label. The same job runs again: the
    # task reads the list, finds the label, and ends with an error.
    dataset, apply_input, applied = APPLY[version].run(str(tmp_path))
    (label,) = applied.records
    before = (Path(dataset.folder) / label.path / "zarr.json").read_text()
    harness = HARNESS[version]
    job = apply_input.jobs[0].job.model_copy(update={"run": uuid4(), "job": uuid4()})
    with pytest.raises(harness.TaskFailed):
        harness.run_job(job, str(tmp_path / "work"))
    assert (Path(dataset.folder) / label.path / "zarr.json").read_text() == before


# --- delete --------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_delete_the_node_leaves_the_ledger_its_list_and_its_folder(tmp_path, version):
    dataset, applied, (first, second) = DELETE[version].run(str(tmp_path))
    (label,) = applied.records
    assert first.removed == (NodeRef(path=LABEL[version]),)
    # The job of the label is no longer applied.
    assert first.job_hashes == (applied.jobs[0].hash,)
    ledger = (Path(dataset.folder) / "fractal" / "ledger.jsonl").read_text().splitlines()
    assert [json.loads(line)["line"] for line in ledger] == ["node", "job", "state"]
    assert LedgerLine.model_validate_json(ledger[-1]).root == StateLine(
        line="state", hash=label.hash, state="gone"
    )
    assert not (Path(dataset.folder) / label.path).exists()
    if version == "0.5":
        labels = read(Path(dataset.folder) / IMAGE[version] / "labels" / "zarr.json")
        assert labels["attributes"]["ome"]["labels"] == []
    else:
        well = read(Path(dataset.folder) / INSIDE[version] / "collection.json")
        assert [entry["name"] for entry in well["ome"]["nodes"]] == ["0", "1", "2"]
    # The delete can run again: the delete result is the same.
    assert second == first


# --- scan ----------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONS)
def test_scan_two_probes_change_the_list_of_the_scan(tmp_path, version):
    (first, second), listed = SCAN[version].run(str(tmp_path))
    (scan,) = first.scans
    # The first probe: three new units, inside the dataset.
    assert [node.id for node in scan.new] == ["unit/a", "unit/b", "unit/c"]
    assert (scan.changed, scan.same, scan.not_seen) == ((), 0, ())
    assert all(record.type == "auxiliary" for record in first.records)
    assert all(record.fractal.role == "unit" for record in first.records)
    # The second probe: one new, one changed, one the same and one not seen.
    (scan,) = second.scans
    assert (scan.new, scan.changed) == (
        (NodeRef(path=".", id="unit/d"),),
        (NodeRef(path=".", id="unit/b"),),
    )
    assert (scan.same, scan.not_seen) == (1, (NodeRef(path=".", id="unit/c"),))
    # The apply returns a record only for the new unit and the changed unit.
    assert [record.id for record in second.records] == ["unit/b", "unit/d"]
    # The job line of a probe holds each node that the probe returned, and the
    # two probes have the same hash: the hash of the provenance of the probe.
    assert len(second.jobs[0].nodes) == 3
    assert first.jobs[0].hash == second.jobs[0].hash
    # The list of the scan: the units a, the new b, c and d. The old b is gone.
    old_b = first.records[1].hash
    assert len(listed) == 4 and old_b not in listed
    assert {record.hash for record in second.records} <= listed


@pytest.mark.parametrize("version", VERSIONS)
def test_scan_the_hash_of_a_unit_comes_from_the_node(tmp_path, version):
    (first, _), _ = SCAN[version].run(str(tmp_path))
    unit = first.records[0]
    node = {
        "type": "auxiliary",
        "role": "unit",
        "name": "a",
        "path": ".",
        "value": unit.value,
    }
    text = json.dumps({"scheme": 1, "node": node}, sort_keys=True, separators=(",", ":"))
    assert unit.hash == hashlib.sha256(text.encode()).hexdigest()
    assert (unit.provenance.scan, unit.key, unit.output) == ("find_units", "a", "unit")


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
    lists = {"import": {image.hash}}
    plan = make_plan(workflow, rounds.DEFINITIONS, uuid4(), dataset, [root, image], set(), lists)
    assert plan.jobs == ()
    (refused,) = plan.refused
    assert refused.step == "segment"
    assert refused.text == "the parameters of segment: 3 is not of type 'string'"
    # A refused candidate does not keep its step open. The later step is blocked.
    segment, measure, _ = plan.steps
    assert (segment.refused, segment.closed) == (1, True)
    assert (measure.blocked, measure.closed) == (1, True)
