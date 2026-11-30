"""The witness of the run chapter, for OME-Zarr 1.x.

The workflow has two steps. A ``convert`` step made the dataset of the node
witness, and a ``segment`` step makes one label for each image. The script
shows four things:

- A first run makes the three labels.
- A second run of the same workflow makes no job, because the nodes exist.
- The user changes a parameter of ``segment``. The third run deletes the three
  labels and makes them again.
- A person keeps one label, and the user changes the parameter back. The plan
  deletes two labels, makes two jobs, and has one frozen job.

See ``docs/run.md``.

    uv run python -m mock.witnesses.run_1x
"""

import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.node.common import Kept, NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import Plan, StepCounts
from fractal_spec.models.task.common import Accepts, PrimaryArgument, TaskDefinition
from fractal_spec.models.workflow.common import Workflow
from mock.framework.apply_1x import apply_step
from mock.framework.delete_1x import delete_nodes
from mock.framework.harness_1x import InvalidResult, TaskFailed, run_job
from mock.framework.plan import make_plan
from mock.tasks.segment_1x import DEFINITION as SEGMENT
from mock.witnesses.node_1x import build

OUT = Path(__file__).parent / "out" / "run_1x"

# The task of the first step. The node witness wrote its nodes by hand, so the
# task never runs here. The plan needs only its node arguments.
CONVERT = TaskDefinition(
    name="convert",
    command="convert",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="dataset", accepts=Accepts(type="collection")),
    parameters={"type": "object"},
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


def one_run(
    workflow: Workflow, dataset: DatasetRecord, records: list[NodeRecord], work: str
) -> tuple[list[NodeRecord], list[StepCounts], str]:
    """One run of ``workflow``, in the order of ``docs/run.md``. Return the node
    records after the run, the counts of each step, and the end state."""
    run_id = uuid4()
    counts = []

    # The plan before the first step, then one plan for each step, in the order
    # of the workflow.
    for step in [None, *workflow.steps]:
        # 1. The plan, from the records as they are now.
        definition = DEFINITIONS[step.task.name] if step else None
        plan = make_plan(workflow, step, definition, run_id, dataset, records)

        # 2. The delete. Then the server removes the node record of each
        #    removed node. Here no kept mark is on disk only.
        removed = []
        if plan.deletes:
            removed = delete_nodes(dataset, records, list(plan.deletes)).removed
            records = [r for r in records if NodeRef(path=r.path, id=r.id) not in removed]

        # 3. The jobs. A failed job does not stop the other jobs.
        failed = 0
        for job in plan.jobs:
            try:
                run_job(job, work)
            except (TaskFailed, InvalidResult):
                failed += 1

        # 4. The apply, on the job results of these jobs. Then the server adds
        #    the new node records.
        applied = apply_step(dataset, records, run_id, [job.job for job in plan.jobs])
        records = [*records, *applied.records]

        # 5. The counts of the step.
        if step is not None:
            counts.append(
                StepCounts(
                    step=step.id,
                    deleted=len(removed),
                    done=len(plan.jobs) - failed,
                    failed=failed,
                    exist=len(plan.exist),
                    frozen=len(plan.frozen),
                    skipped=len(plan.skipped),
                    blocked=len(plan.blocked),
                    refused=len(plan.refused),
                    refused_changesets=len(applied.refused),
                )
            )

    # The run is complete when no job is failed, blocked or refused, and the
    # apply refused no changeset.
    wrong = sum(c.failed + c.blocked + c.refused + c.refused_changesets for c in counts)
    state = "complete" if wrong == 0 else "incomplete"
    for c in counts:
        print(f"  {c.step}: {c.deleted} deleted, {c.done} done, {c.exist} exist")
    print(f"  the run is {state}")
    return records, counts, state


def run(root: str) -> tuple[list[list[StepCounts]], list[str], Plan]:
    """Write the dataset of the node witness in ``<root>/dataset`` and run the
    workflow three times. Return the counts and the end state of each run, and
    the plan of ``segment`` with a kept label."""
    dataset, records = build(f"{root}/dataset")
    work = f"{root}/work"
    all_counts, states = [], []

    # 1. The first run. The nodes of ``convert`` exist, so the engine makes no
    #    job for it. The engine makes one job of ``segment`` for each image.
    print("run 1")
    records, counts, state = one_run(Workflow.model_validate(WORKFLOW), dataset, records, work)
    all_counts.append(counts)
    states.append(state)

    # 2. The second run, with the same workflow. Every node exists, so the
    #    engine makes no job.
    print("run 2, the same workflow")
    records, counts, state = one_run(Workflow.model_validate(WORKFLOW), dataset, records, work)
    all_counts.append(counts)
    states.append(state)

    # 3. The user changes a parameter of ``segment``. No job that the workflow
    #    asks for gives the provenance of the three labels. The run deletes
    #    them and makes three labels with the new name.
    changed = json.loads(json.dumps(WORKFLOW))
    changed["steps"][1]["parameters"] = {"label_name": "cells"}
    print("run 3, with label_name = cells")
    records, counts, state = one_run(Workflow.model_validate(changed), dataset, records, work)
    all_counts.append(counts)
    states.append(state)

    # 4. A person keeps the label of the first image. The mark is in the
    #    document of the label and in its node record.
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
    #    that made the kept label is a frozen job: the engine does not delete
    #    its label and does not make the job again. The other two labels are
    #    deleted and made again.
    workflow = Workflow.model_validate(WORKFLOW)
    plan = make_plan(workflow, workflow.steps[1], SEGMENT, uuid4(), dataset, records)
    print("the plan of segment, with one kept label and label_name = nuclei")
    print(f"  deletes: {[node.path for node in plan.deletes]}")
    print(f"  jobs: {[job.primary.node.path for job in plan.jobs]}")
    print(f"  frozen: {[(job.primary.path, job.kept.path) for job in plan.frozen]}")

    return all_counts, states, plan


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
