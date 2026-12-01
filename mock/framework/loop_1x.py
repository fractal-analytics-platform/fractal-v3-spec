"""The loop of the engine for OME-Zarr 1.x: one run of a workflow.

The loop requests each plan and starts the delete, the jobs and the apply, in
the order of ``docs/run.md``. The loop holds no state of its own. It reads and
writes the records of ``docs/run-records.md`` in ``db``, the database of the
server. Here the database is one dictionary in memory:

- ``nodes``: the node records, a list,
- ``runs``: the run records, by the id of the run,
- ``jobs``: the job records, by the id of the job,
- ``delete``: the stored delete, or nothing.
"""

from datetime import UTC, datetime
from uuid import uuid4

from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord
from fractal_spec.models.run.common import RunRequest, StepCounts
from fractal_spec.models.run.db import JobRecord, RunRecord, StoredDelete
from fractal_spec.models.task.common import TaskDefinition
from fractal_spec.models.workflow.common import Workflow
from mock.framework.apply_1x import apply_step
from mock.framework.delete_1x import delete_nodes
from mock.framework.harness_1x import InvalidResult, TaskFailed, run_job
from mock.framework.plan import make_plan


class RunRefused(Exception):
    """The server does not start this run."""


def run_workflow(
    workflow: Workflow,
    definitions: dict[str, TaskDefinition],
    dataset: DatasetRecord,
    db: dict,
    work: str,
    stop: str | None = None,
) -> RunRecord:
    """One run of ``workflow`` on ``dataset``. Return the run record. ``stop``
    is for the witness: the run stops before its first ``delete``, or after its
    first ``jobs``, as if the server failed there. The run record stays active."""

    # 1. One run at a time for a dataset. The server refuses a run while a run
    #    record is active.
    if any(run.state == "active" for run in db["runs"].values()):
        raise RunRefused("a run is active for the dataset")
    run_id = uuid4()
    db["runs"][run_id] = RunRecord(
        run=run_id,
        dataset=dataset.name,
        request=RunRequest(dataset=dataset.name),
        workflow=workflow,
        state="active",
        started=datetime.now(UTC),
    )

    # 2. A stored delete of an earlier run comes first, before any plan. A
    #    delete that started is finished. One write removes the node records,
    #    writes the kept marks that the delete found, and removes the stored
    #    delete.
    if db["delete"] is not None:
        result = delete_nodes(dataset, db["nodes"], list(db["delete"].nodes))
        found = {(kept.node.path, kept.node.id): kept.kept for kept in result.kept}
        db["nodes"] = [
            r.model_copy(update={"kept": found.get((r.path, r.id), r.kept)})
            for r in db["nodes"]
            if NodeRef(path=r.path, id=r.id) not in result.removed
        ]
        db["delete"] = None

    # 3. The jobs of an earlier run that ended and that no apply read. The
    #    apply receives the id of that run and the ids of these jobs. One write
    #    adds the node records and marks the job records.
    left = [job for job in db["jobs"].values() if job.state == "done" and not job.applied]
    for old_run in sorted({job.run for job in left}, key=str):
        ids = [job.job for job in left if job.run == old_run]
        applied = apply_step(dataset, db["nodes"], old_run, ids)
        db["nodes"] = [*db["nodes"], *applied.records]
        for id in ids:
            db["jobs"][id] = db["jobs"][id].model_copy(update={"applied": True})

    # The plan before the first step, then one plan for each step, in the order
    # of the workflow.
    counts = []
    for step in [None, *workflow.steps]:
        # 4. The plan, from the node records as they are now.
        definition = definitions[step.task.name] if step else None
        plan = make_plan(workflow, step, definition, run_id, dataset, db["nodes"])

        # 5. The delete. The loop stores the nodes to delete before the delete starts.
        #    When the delete finds a kept mark on disk, it removes nothing. The
        #    write puts the kept mark in the node record, and the engine returns
        #    the plan again.
        removed = []
        while plan.deletes:
            db["delete"] = StoredDelete(run=run_id, dataset=dataset.name, nodes=plan.deletes)
            if stop == "delete":
                return db["runs"][run_id]
            result = delete_nodes(dataset, db["nodes"], list(plan.deletes))
            found = {(kept.node.path, kept.node.id): kept.kept for kept in result.kept}
            db["nodes"] = [
                r.model_copy(update={"kept": found.get((r.path, r.id), r.kept)})
                for r in db["nodes"]
                if NodeRef(path=r.path, id=r.id) not in result.removed
            ]
            db["delete"] = None
            removed += result.removed
            if not result.kept:
                break
            plan = make_plan(workflow, step, definition, run_id, dataset, db["nodes"])

        # 6. The jobs. One job record for each job. A failed job does not stop
        #    the other jobs, and its job record has a short text of the error.
        for job in plan.jobs:
            db["jobs"][job.job] = JobRecord(
                run=run_id, job=job.job, step=job.step, primary=job.primary.node, state="submitted"
            )
        #    The loop takes the part of a local runner here: it runs one job
        #    after the other, and writes the state and the two times of each job.
        for job in plan.jobs:
            update = {"state": "done", "started": datetime.now(UTC)}
            try:
                run_job(job, work)
            except (TaskFailed, InvalidResult) as error:
                update = {**update, "state": "failed", "error": str(error)}
            update["ended"] = datetime.now(UTC)
            db["jobs"][job.job] = db["jobs"][job.job].model_copy(update=update)
        if stop == "jobs" and plan.jobs:
            return db["runs"][run_id]

        # 7. The apply, on the job results of these jobs. One write adds the
        #    node records and marks the job records.
        applied = apply_step(dataset, db["nodes"], run_id, [job.job for job in plan.jobs])
        db["nodes"] = [*db["nodes"], *applied.records]
        for job in plan.jobs:
            db["jobs"][job.job] = db["jobs"][job.job].model_copy(update={"applied": True})

        # 8. The counts of the step.
        if step is not None:
            states = [db["jobs"][job.job].state for job in plan.jobs]
            counts.append(
                StepCounts(
                    step=step.id,
                    deleted=len(removed),
                    done=states.count("done"),
                    failed=states.count("failed"),
                    exist=len(plan.exist),
                    frozen=len(plan.frozen),
                    excluded=len(plan.excluded),
                    blocked=len(plan.blocked),
                    refused=len(plan.refused),
                    refused_changesets=len(applied.refused),
                )
            )
            db["runs"][run_id] = db["runs"][run_id].model_copy(update={"counts": tuple(counts)})

    # 9. The end state and the time of the end. The run is complete when no job is failed or
    #    refused, and the apply refused no changeset. A blocked job does not decide the end state.
    wrong = sum(c.failed + c.refused + c.refused_changesets for c in counts)
    state = "complete" if wrong == 0 else "incomplete"
    ended = {"state": state, "ended": datetime.now(UTC)}
    db["runs"][run_id] = db["runs"][run_id].model_copy(update=ended)
    return db["runs"][run_id]
