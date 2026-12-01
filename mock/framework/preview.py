"""The preview of the engine: what a run deletes and what a run leaves frozen.

The preview is a function on documents, as the plan is. It asks for the plan of
each step on the records as they are now, with no run and no new node. The
records have the same shape for every OME-Zarr version, so one file serves
both. See ``docs/run.md``.
"""

from uuid import uuid4

from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import Preview, StepPreview
from fractal_spec.models.task.common import TaskDefinition
from fractal_spec.models.workflow.common import Workflow
from mock.framework.plan import make_plan


def make_preview(
    workflow: Workflow,
    definitions: dict[str, TaskDefinition],
    dataset: DatasetRecord,
    records: list[NodeRecord],
) -> Preview:
    """The preview of ``workflow`` for ``records`` as they are now."""
    by_place = {(record.path, record.id): record for record in records}
    in_workflow = [step.id for step in workflow.steps]

    def above(record):
        # The nodes that the node comes from: the nodes that its job took, and
        # the node that holds it.
        found = [record.provenance.primary.node, record.parent]
        for used in record.provenance.secondary.values():
            found += list(used) if isinstance(used, tuple) else [used]
        return [(used.path, used.id) for used in found if used is not None]

    # 1. The nodes of the frozen jobs: each kept node, and the walk to the
    #    nodes that it comes from. The same walk as in the plan.
    frozen, walk = set(), [r for r in records if r.kept is not None]
    while walk:
        node = walk.pop()
        if node.provenance is None or (node.path, node.id) in frozen:
            continue
        for mate in [record for record in records if record.provenance == node.provenance]:
            frozen.add((mate.path, mate.id))
            walk += [by_place[place] for place in above(mate)]

    # ``group`` gives the group of each node that a run deletes for sure:
    # ``deleted`` or ``overwrite``. ``maybe`` holds the nodes of the fourth
    # group. ``makes_nodes`` holds the steps with at least one job in this run.
    group, maybe, makes_nodes, frozen_jobs = {}, set(), set(), {}

    for step in [None, *workflow.steps]:
        # 2. The plan of the step, on the records without the nodes that a
        #    run deletes for sure before this step. The id of the run is of
        #    no use here.
        left = [r for r in records if (r.path, r.id) not in group]
        definition = definitions[step.task.name] if step else None
        plan = make_plan(workflow, step, definition, uuid4(), dataset, left)
        if plan.jobs:
            makes_nodes.add(step.id)
        if plan.frozen:
            frozen_jobs[step.id] = plan.frozen

        # 3. The sure deletes. A node of the step is an overwrite when the plan
        #    has a job for its primary node. A node that the engine found
        #    through the records takes the group of the node that it comes
        #    from. A node of a step that the workflow no longer has is deleted.
        again = [job.primary.node for job in plan.jobs]
        todo = [by_place[(node.path, node.id)] for node in plan.deletes]
        while todo:
            record = todo.pop(0)
            of = record.provenance.step
            if step is not None and of == step.id:
                made = record.provenance.primary.node in again
            elif of not in in_workflow:
                made = False
            else:
                groups = [group.get(place) for place in above(record)]
                if not any(groups):
                    todo.append(record)  # its nodes above come later in the list
                    continue
                made = "deleted" not in groups
            group[(record.path, record.id)] = "overwrite" if made else "deleted"
            if made:
                makes_nodes.add(of)

        # 4. The group maybe overwrite. A new node can change the inputs of a job
        #    only through a node argument that takes a list of nodes or that is
        #    optional. The nodes of the step are in the group when such a node
        #    argument reads a step that has jobs in this run.
        if step is None:
            continue
        reads = set()
        for name, selection in step.secondary.items():
            argument = definition.secondary[name]
            if not (argument.many or argument.optional):
                continue
            if selection.type == "from":
                reads |= set(selection.steps)
            if selection.type == "related":
                reads |= {one for filter in selection.path for one in filter.steps}
        if reads & makes_nodes:
            for record in left:
                place = (record.path, record.id)
                of_step = record.provenance is not None and record.provenance.step == step.id
                if of_step and place not in frozen and place not in group:
                    maybe.add(place)
                    makes_nodes.add(step.id)

    # 5. The engine follows the records from each node of the fourth group, as
    #    a run does.
    found_more = True
    while found_more:
        found_more = False
        for record in records:
            place = (record.path, record.id)
            if record.provenance is None or place in maybe | frozen or place in group:
                continue
            if any(one in maybe for one in above(record)):
                maybe.add(place)
                found_more = True

    # 6. One part for each step with at least one node in a group. A step that
    #    the workflow no longer has comes first.
    def nodes_of(step_id, places):
        chosen = [place for place in places if by_place[place].provenance.step == step_id]
        return [NodeRef(path=path, id=id) for path, id in sorted(chosen, key=str)]

    gone = sorted({by_place[p].provenance.step for p in group} - set(in_workflow))
    parts = []
    for step_id in [*gone, *in_workflow]:
        part = StepPreview(
            step=step_id,
            frozen=frozen_jobs.get(step_id, ()),
            deleted=nodes_of(step_id, [p for p, g in group.items() if g == "deleted"]),
            overwrite=nodes_of(step_id, [p for p, g in group.items() if g == "overwrite"]),
            maybe_overwrite=nodes_of(step_id, maybe),
        )
        if part.frozen or part.deleted or part.overwrite or part.maybe_overwrite:
            parts.append(part)
    return Preview(steps=parts)
