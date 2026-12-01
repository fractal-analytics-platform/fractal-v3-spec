"""The witness of the records of a run, for OME-Zarr 1.x.

The workflow and the dataset are the ones of the run witness. Two runs stop in
the middle, and the next run loses nothing:

- Run 1 stops after the jobs of ``segment``, before their apply. The server
  refuses a second run while run 1 is active. Then the server ends run 1 as
  stopped. Run 2 starts the apply for the jobs of run 1, and creates no job.
- The user changes a parameter. Run 3 stores its delete and stops before the
  delete starts. The user changes the parameter back. Run 4 finishes the
  stored delete first, and then creates the three labels again.

- A user deletes one label outside a run. Run 5 creates only that label again.

See ``docs/run-records.md`` and ``docs/delete.md``.

    uv run python -m mock.witnesses.run_records_1x
"""

import json
import shutil
from pathlib import Path

from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.run.db import RunRecord, StoredDelete
from fractal_spec.models.workflow.common import Workflow
from mock.framework.delete_1x import delete_nodes
from mock.framework.loop_1x import RunRefused, run_workflow
from mock.witnesses.node_1x import build
from mock.witnesses.run_1x import DEFINITIONS, WORKFLOW

OUT = Path(__file__).parent / "out" / "run_records_1x"


def run(root: str) -> tuple[dict, list[RunRecord], str]:
    """Write the dataset of the node witness in ``<root>/dataset`` and run the
    workflow five times. Return the database, the five run records, and why the
    server refused a run."""
    dataset, records = build(f"{root}/dataset")
    work = f"{root}/work"
    db = {"nodes": records, "runs": {}, "jobs": {}, "delete": None}
    workflow = Workflow.model_validate(WORKFLOW)

    # 1. Run 1 stops after the jobs of ``segment``. The three job results are
    #    on disk, the three job records are done, and no apply read them.
    first = run_workflow(workflow, DEFINITIONS, dataset, db, work, stop="jobs")
    print(f"run 1 is {first.state}, with {len(db['nodes'])} node records")
    print(f"  job records: {[(job.state, job.applied) for job in db['jobs'].values()]}")

    # 2. The server refuses a second run while run 1 is active.
    try:
        run_workflow(workflow, DEFINITIONS, dataset, db, work)
    except RunRefused as error:
        refused = str(error)
        print(f"refused: {refused}")

    # 3. No loop holds run 1 any more, and every job of run 1 is at an end
    #    state. So the server ends run 1 as stopped.
    db["runs"][first.run] = first.model_copy(update={"state": "stopped"})

    # 4. Run 2 starts the apply for the three jobs of run 1. Then the three
    #    labels have node records, and the engine creates no job.
    second = run_workflow(workflow, DEFINITIONS, dataset, db, work)
    print(f"run 2 is {second.state}, with {len(db['nodes'])} node records")
    print(f"  segment: {second.counts[1].done} done, {second.counts[1].exist} exist")

    # 5. The user changes a parameter of ``segment``. Run 3 stores the delete
    #    of the three labels and stops before the delete starts.
    changed = json.loads(json.dumps(WORKFLOW))
    changed["steps"][1]["parameters"] = {"label_name": "cells"}
    third = run_workflow(Workflow.model_validate(changed), DEFINITIONS, dataset, db, work, "delete")
    db["runs"][third.run] = third.model_copy(update={"state": "stopped"})
    print(f"run 3 stored a delete of {len(db['delete'].nodes)} nodes and stopped")

    # 6. The user changes the parameter back, so the workflow requires the
    #    three labels again. A delete that started is finished: run 4 removes
    #    the three labels first. Then the engine creates the three jobs again.
    fourth = run_workflow(workflow, DEFINITIONS, dataset, db, work)
    print(f"run 4 is {fourth.state}, with {len(db['nodes'])} node records")
    print(f"  segment: {fourth.counts[1].done} done, {fourth.counts[1].exist} exist")

    # 7. A user starts a delete outside a run, for the label of the first
    #    image. No run record is active, and the label is not a kept node. No
    #    job created a node from the label and no node is inside it, so the
    #    stored delete has the label only. The server writes the stored delete before the
    #    delete starts, with no id of a run. Run 5 creates the job of the label
    #    again, and no other job.
    label = next(record for record in db["nodes"] if record.fractal.role == "label")
    nodes = [NodeRef(path=label.path, id=label.id)]
    db["delete"] = StoredDelete(dataset=dataset.name, nodes=nodes)
    result = delete_nodes(dataset, db["nodes"], nodes)
    db["nodes"] = [r for r in db["nodes"] if NodeRef(path=r.path, id=r.id) not in result.removed]
    db["delete"] = None
    print(f"a user deleted {[node.path for node in result.removed]}")
    fifth = run_workflow(workflow, DEFINITIONS, dataset, db, work)
    print(f"run 5 is {fifth.state}")
    print(f"  segment: {fifth.counts[1].done} done, {fifth.counts[1].exist} exist")

    runs = [db["runs"][run.run] for run in [first, second, third, fourth, fifth]]
    return db, runs, refused


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
