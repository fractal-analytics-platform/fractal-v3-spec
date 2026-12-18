"""The files of ``json_examples/`` follow the models."""

import json
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import TypeAdapter

from fractal_spec.models.changeset.common import ProbeProvenance
from fractal_spec.models.changeset.v1x import TaskOutput1x
from fractal_spec.models.ledger.common import LedgerLine
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import Plan
from fractal_spec.models.run.db import JobRecord
from fractal_spec.models.task.common import ScanInput
from fractal_spec.models.workflow.common import Workflow
from mock.examples.rounds import DEFINITIONS
from mock.framework.plan import make_plan

EXAMPLES = Path(__file__).parent.parent / "json_examples"


@pytest.mark.parametrize("example", ["planning_base", "planning_update"])
def test_the_plan_of_an_example_is_the_plan_of_its_inputs(example):
    folder = EXAMPLES / example
    read = {file.stem: json.loads(file.read_text()) for file in folder.glob("*.json")}

    # 1. Each file follows its model.
    workflow = Workflow.model_validate(read["workflow"])
    records = TypeAdapter(list[NodeRecord]).validate_python(read["node_records"])
    plan = Plan.model_validate(read["plan"])

    # 2. The data that the example leaves out: the dataset record, and the list
    #    of the scan, which holds each node of the probe.
    (job, _) = plan.jobs
    dataset = DatasetRecord(
        name="screen", folder=job.dataset_folder, ome_zarr_version=job.ome_zarr_version
    )
    probed = [record for record in records if isinstance(record.provenance, ProbeProvenance)]
    lists = {"import": {record.hash for record in probed}}
    applied = set(read.get("applied_jobs", []))

    # 3. The plan of the mock from these inputs is the plan of the example. The
    #    plan creates a new id for each job, so the test does not compare it.
    made = make_plan(workflow, DEFINITIONS, job.run, dataset, records, applied, lists)
    assert len(made.jobs) == len(plan.jobs)
    for one, expected in zip(made.jobs, plan.jobs, strict=True):
        assert one.model_copy(update={"job": expected.job}) == expected
    assert made.model_copy(update={"jobs": plan.jobs}) == plan


def test_planning_update_starts_from_planning_base():
    base = json.loads((EXAMPLES / "planning_base" / "workflow.json").read_text())
    update = json.loads((EXAMPLES / "planning_update" / "workflow.json").read_text())
    assert base["steps"][0]["parameters"] == {"label_name": "nuclei", "threshold": 0.5}
    assert update["steps"][0]["parameters"] == {"label_name": "nuclei", "threshold": 0.3}
    base["steps"][0]["parameters"] = update["steps"][0]["parameters"]
    assert base == update


def test_the_files_of_scan_units_follow_the_models_of_the_scan():
    folder = EXAMPLES / "scan_units"
    ScanInput.model_validate_json((folder / "scan_input.json").read_text())
    output = TaskOutput1x.model_validate_json((folder / "task_output.json").read_text())
    # Each parent is the dataset, or a node of another changeset.
    written = {"."} | {one.node.path for one in output.changesets if one.type == "add_node"}
    assert all(one.parent.path in written for one in output.changesets)


def test_the_ledger_of_ledger_timeline_changes_only_at_the_apply():
    folder = EXAMPLES / "ledger_timeline"
    read = {file.stem: json.loads(file.read_text()) for file in folder.glob("*.json")}
    records = TypeAdapter(list[JobRecord])
    moments = [records.validate_python(read[f"{n}_job_records"]) for n in (1, 2, 3)]
    for name in ("1_ledger", "2_ledger"):
        TypeAdapter(list[LedgerLine]).validate_python(read[name])

    # 1. The two jobs are the jobs of the plan of ``planning_base``.
    plan = json.loads((EXAMPLES / "planning_base" / "plan.json").read_text())
    for moment in moments:
        assert [(one.job, one.hash) for one in moment] == [
            (UUID(job["job"]), job["hash"]) for job in plan["jobs"]
        ]
    assert [[one.state for one in moment] for moment in moments] == [
        ["submitted", "submitted"],
        ["applied", "running"],
        ["applied", "failed"],
    ]

    # 2. The apply adds two lines for the applied job, the job line last. The
    #    ledger holds no line for the failed job.
    before, after = read["1_ledger"], read["2_ledger"]
    assert after[: len(before)] == before
    (node, job) = after[len(before) :]
    (done, failed) = moments[2]
    assert (node["line"], job["line"]) == ("node", "job")
    assert job["hash"] == node["job_hash"] == done.hash and job["nodes"] == [node["hash"]]
    assert failed.hash not in json.dumps(after)
