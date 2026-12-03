"""The witness of the run chapter, for OME-Zarr 1.x.

The workflow has two steps. A ``convert`` step created the dataset of the node
witness, and a ``segment`` step creates one label for each image. The script
shows four cases:

- A first run creates the three labels.
- A second run of the same workflow creates no job, because the nodes exist.
- The user changes a parameter of ``segment``. The third run deletes the three
  labels and creates them again.
- A user keeps one label, and the user changes the parameter back. The plan
  deletes two labels, creates two jobs, and has one frozen job. The preview says
  the same before a run.

See ``docs/run.md``.

    uv run python -m mock.witnesses.run_1x
"""

import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.delete.common import Kept
from fractal_spec.models.run.common import Plan, Preview
from fractal_spec.models.run.db import RunRecord
from fractal_spec.models.task.common import Accepts, PrimaryArgument, TaskDefinition
from fractal_spec.models.workflow.common import Workflow
from mock.framework.loop_1x import run_workflow
from mock.framework.plan import make_plan
from mock.framework.preview import make_preview
from mock.tasks.segment_1x import DEFINITION as SEGMENT
from mock.witnesses.node_1x import build

OUT = Path(__file__).parent / "out" / "run_1x"

# The task of the first step. The node witness wrote its nodes directly on disk, so the
# task never runs here. The plan needs only its node arguments.
CONVERT = TaskDefinition(
    name="convert",
    command="convert",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="dataset", accepts=Accepts(type="collection")),
    parameters={"type": "object"},
    # The mock declares no output yet, so the definition says nothing about them.
    other_outputs=True,
)
DEFINITIONS = {"convert": CONVERT, "segment": SEGMENT}

WORKFLOW = {
    "steps": [
        {
            "id": "convert",
            "name": "Convert the plate",
            "task": {"package": "example-tasks", "name": "convert", "version": "1.0.0"},
            "parameters": {},
            "primary": {"type": "dataset"},
        },
        {
            "id": "segment",
            "name": "Segment the nuclei",
            "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
            "parameters": {"label_name": "nuclei"},
            "primary": {
                "type": "from",
                "steps": ["convert"],
                "where": [{"type": "equals", "attribute": "role", "value": "image"}],
            },
            # The well above the image of the job. The label goes inside it.
            "secondary": {
                "container": {
                    "type": "related",
                    "path": [
                        {
                            "type": "ancestor_of",
                            "steps": ["convert"],
                            "where": [{"type": "equals", "attribute": "role", "value": "well"}],
                        }
                    ],
                }
            },
        },
    ]
}


def show(run: RunRecord) -> None:
    for c in run.counts:
        print(f"  {c.step}: {c.deleted} deleted, {c.done} done, {c.exist} exist")
    print(f"  the run is {run.state}")


def run(root: str) -> tuple[list[RunRecord], Plan, Preview]:
    """Write the dataset of the node witness in ``<root>/dataset`` and run the
    workflow three times, with the loop of the mock. Return the three run
    records, and the plan of ``segment`` and the preview with a kept label."""
    dataset, records = build(f"{root}/dataset")
    work = f"{root}/work"
    # The database of the server, in memory. See ``mock/framework/loop_1x.py``.
    db = {"nodes": records, "runs": {}, "jobs": {}, "delete": None}
    runs = []

    # 1. The first run. The nodes of ``convert`` exist, so the engine creates no
    #    job for it. The engine creates one job of ``segment`` for each image.
    print("run 1")
    runs.append(run_workflow(Workflow.model_validate(WORKFLOW), DEFINITIONS, dataset, db, work))
    show(runs[-1])

    # 2. The second run, with the same workflow. Every node exists, so the
    #    engine creates no job.
    print("run 2, the same workflow")
    runs.append(run_workflow(Workflow.model_validate(WORKFLOW), DEFINITIONS, dataset, db, work))
    show(runs[-1])

    # 3. The user changes a parameter of ``segment``. No job that the workflow
    #    requires has the provenance of the three labels. The run deletes
    #    them and creates three labels with the new name.
    changed = json.loads(json.dumps(WORKFLOW))
    changed["steps"][1]["parameters"] = {"label_name": "cells"}
    print("run 3, with label_name = cells")
    runs.append(run_workflow(Workflow.model_validate(changed), DEFINITIONS, dataset, db, work))
    show(runs[-1])

    # 4. A user keeps the label of the first image. The mark is in the
    #    document of the label and in its node record.
    records = db["nodes"]
    label = next(record for record in records if record.name == "cells")
    file = Path(dataset.folder) / label.path / "zarr.json"
    document = json.loads(file.read_text())
    document["attributes"]["ome"]["traits"].append(
        {"type": "https://fractal.design/v3/kept", "reason": "corrected by hand"}
    )
    file.write_text(json.dumps(document, indent=2) + "\n")
    kept = label.model_copy(update={"kept": Kept(reason="corrected by hand")})
    records = [kept if record is label else record for record in records]

    # 5. The user changes the parameter back. The plan needs no run. The job
    #    that created the kept label is a frozen job: the engine does not delete
    #    its label and does not create the job again. The other two labels are
    #    deleted and created again.
    workflow = Workflow.model_validate(WORKFLOW)
    plan = make_plan(workflow, workflow.steps[1], SEGMENT, uuid4(), dataset, records)
    print("the plan of segment, with one kept label and label_name = nuclei")
    print(f"  deletes: {[node.path for node in plan.deletes]}")
    print(f"  jobs: {[job.primary.node.path for job in plan.jobs]}")
    print(f"  frozen: {[(job.primary.path, job.kept.path) for job in plan.frozen]}")

    # 6. The preview, for the same workflow and the same records. The user
    #    reads it before a run: one frozen job, and two labels that a run
    #    deletes and whose job runs again.
    preview = make_preview(workflow, DEFINITIONS, dataset, records)
    print("the preview")
    for part in preview.steps:
        print(
            f"  {part.step}, frozen: {[(job.primary.path, job.kept.path) for job in part.frozen]}"
        )
        print(f"  {part.step}, deleted: {[node.path for node in part.deleted]}")
        print(f"  {part.step}, overwrite: {[node.path for node in part.overwrite]}")
        print(f"  {part.step}, maybe overwrite: {[node.path for node in part.maybe_overwrite]}")

    return runs, plan, preview


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
