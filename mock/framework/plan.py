"""The plan of the engine: the nodes to delete and the jobs to run, for one step.

The plan is a function on documents: the workflow, a task definition and the
records. It opens no file and reads no state of a run. The records have the
same shape for every OME-Zarr version, so one file serves both. See
``docs/run.md``.
"""

from uuid import UUID

from fractal_spec.models.changeset.common import Provenance
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import FrozenJob, JobNotMade, Plan
from fractal_spec.models.task.common import TaskDefinition
from fractal_spec.models.workflow.common import Step, Workflow
from mock.framework.job import InvalidJob, make_job
from mock.framework.selection import resolve_step


def make_plan(
    workflow: Workflow,
    step: Step | None,
    definition: TaskDefinition | None,
    run: UUID,
    dataset: DatasetRecord,
    records: list[NodeRecord],
) -> Plan:
    """The plan of ``step`` for ``records`` as they are now. Without a step, the
    plan before the first step: the nodes of the steps that ``workflow`` no
    longer has."""
    by_place = {(record.path, record.id): record for record in records}

    def inputs(record):
        # The nodes that the job of the node took: primary and secondary, alone
        # or in a list.
        found = [record.provenance.primary.node]
        for used in record.provenance.secondary.values():
            found += list(used) if isinstance(used, tuple) else [used]
        return [used for used in found if used is not None]

    # 1. The frozen jobs. A kept node comes from the nodes that its job took,
    #    and is inside the node that holds it. The engine walks from each kept
    #    node to these nodes, and from them again. Two nodes with the same
    #    provenance are of one job. Every job on the walk is a frozen job.
    #    ``frozen`` holds, for each node of a frozen job, the kept node.
    frozen, seen = {}, []
    for kept in [record for record in records if record.kept is not None]:
        walk = [kept]
        while walk:
            node = walk.pop()
            if node.provenance is None or node.provenance in seen:
                continue
            seen.append(node.provenance)
            for mate in [record for record in records if record.provenance == node.provenance]:
                frozen[(mate.path, mate.id)] = NodeRef(path=kept.path, id=kept.id)
                walk += [by_place[(used.path, used.id)] for used in inputs(mate)]
                walk.append(by_place[(mate.parent.path, mate.parent.id)])

    # 2. The jobs that the workflow requires now. The selections select the nodes
    #    of each job, and the arms give its parameters. A job has one
    #    provenance: the step, the task, the parameters and the inputs.
    wanted, excluded, blocked, refused = [], [], [], []
    if step is not None:
        resolved, excluded, blocked, refused = resolve_step(step, definition, records)
        for nodes, parameters in resolved:
            # The engine refuses a job with values of the parameters that do not
            # follow the schema. The plan names the job with the reason.
            try:
                job = make_job(definition, step.task, run, step.id, dataset, nodes, parameters)
            except InvalidJob as reason:
                refused.append((nodes[definition.primary.name], str(reason)))
                continue
            provenance = Provenance(
                step=job.step,
                task=job.task,
                parameters=job.parameters,
                primary=job.primary,
                secondary=job.secondary,
            )
            wanted.append((job, provenance))

    # 3. The nodes that are not current. A node of the step is current when a job
    #    that the workflow requires now has the provenance of the node.
    #    Before the first step, a node is not current when the workflow no longer
    #    has its step.
    asked = [provenance for _, provenance in wanted]
    steps = [one.id for one in workflow.steps]
    not_valid = []
    for record in records:
        if record.provenance is None:
            continue
        if step is None and record.provenance.step not in steps:
            not_valid.append(record)
        of_step = step is not None and record.provenance.step == step.id
        if of_step and record.provenance not in asked:
            not_valid.append(record)

    # 4. The deletes. The engine deletes each node that is not current, apart from
    #    the nodes of a frozen job. Then the engine follows the records: it
    #    deletes each node that a job created from a deleted node, and each node
    #    inside a deleted node, until it finds no more.
    deletes = {(r.path, r.id) for r in not_valid if (r.path, r.id) not in frozen}
    found_more = True
    while found_more:
        found_more = False
        for record in records:
            if record.provenance is None or (record.path, record.id) in deletes:
                continue
            above = [*inputs(record), record.parent]
            if any((node.path, node.id) in deletes for node in above):
                deletes.add((record.path, record.id))
                found_more = True

    # 5. The jobs. The engine creates no job while a node with the provenance of
    #    the job exists. The engine creates no job again for the primary node of
    #    a frozen job of the step.
    held = {
        (r.provenance.primary.node.path, r.provenance.primary.node.id): frozen[(r.path, r.id)]
        for r in not_valid
        if (r.path, r.id) in frozen
    }
    jobs, exist, frozen_jobs = [], [], []
    for job, provenance in wanted:
        if any(record.provenance == provenance for record in records):
            exist.append(job.primary.node)
        elif (job.primary.node.path, job.primary.node.id) in held:
            kept_node = held[(job.primary.node.path, job.primary.node.id)]
            frozen_jobs.append(FrozenJob(primary=job.primary.node, kept=kept_node))
        else:
            jobs.append(job)

    return Plan(
        step=step.id if step else None,
        deletes=[NodeRef(path=path, id=id) for path, id in sorted(deletes, key=str)],
        jobs=jobs,
        exist=exist,
        frozen=frozen_jobs,
        excluded=[NodeRef(path=node.path, id=node.id) for node, _ in excluded],
        blocked=[
            JobNotMade(primary=NodeRef(path=node.path, id=node.id), reason=reason)
            for node, reason in blocked
        ],
        refused=[
            JobNotMade(primary=NodeRef(path=node.path, id=node.id), reason=reason)
            for node, reason in refused
        ],
    )
