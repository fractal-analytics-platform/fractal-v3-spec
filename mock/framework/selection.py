"""Resolve the selections of a step from the node records. No file is opened.

The records have the same shape for every OME-Zarr version, so one file serves
both. See ``docs/selection.md``.
"""

from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import NodeRecord
from fractal_spec.models.selection.common import DatasetEntry, RelatedSelection
from fractal_spec.models.task.common import TaskDefinition
from fractal_spec.models.workflow.common import Step, WhenNodes


def resolve_step(
    step: Step, definition: TaskDefinition, records: list[NodeRecord]
) -> tuple[list[tuple[dict, dict]], list[tuple], list[tuple], list[tuple]]:
    """The jobs of ``step``: for each node that the primary selection selects, the
    nodes and the parameters of the job. The nodes are one dictionary, with one
    node for each node argument, by name, and a list for a node argument that
    takes many nodes. Then the excluded nodes, the blocked candidates and the
    refused candidates: for each one, its primary node and one reason."""
    by_place = {(record.path, record.id): record for record in records}

    def ancestors(node):
        found = []
        while node.parent is not None:
            node = by_place[(node.parent.path, node.parent.id)]
            found.append(node)
        return found

    def read(node, attribute):
        # ``type``, ``name`` and ``role`` are read on the node itself. A free
        # value is read on the node, or on the nearest ancestor that has the key.
        if attribute == "type":
            return node.type
        if attribute == "name":
            return node.name
        if attribute == "role":
            return node.fractal.role
        key = attribute.removeprefix("values.")
        for holder in [node, *ancestors(node)]:
            if key in holder.fractal.values:
                return holder.fractal.values[key]
        return None

    def holds(predicate, node):
        found = read(node, predicate.attribute)
        if predicate.type == "exists":
            return found is not None
        if predicate.type == "not_exists":
            return found is None
        if predicate.type == "equals":
            return found == predicate.value
        return found != predicate.value

    def made(node, steps, where):
        # One of the named steps created the node, and every predicate holds.
        if node.provenance is None or node.provenance.step not in steps:
            return False
        return all(holds(predicate, node) for predicate in where)

    def gives(selection):
        # The dataset, or the nodes that the named steps created and for which
        # every predicate holds.
        if isinstance(selection.from_[0], DatasetEntry):
            return [by_place[(".", None)]]
        return [node for node in records if made(node, selection.steps, selection.where)]

    def walk(start, path):
        # Each filter of the path maps a set of nodes to a set of nodes, and then
        # filters it. An anchor with many nodes starts the walk at every one of
        # them.
        reached = start if isinstance(start, list) else [start]
        for path_step in path:
            places = {(node.path, node.id) for node in reached}
            if path_step.type == "sibling_of":
                parents = {(node.parent.path, node.parent.id) for node in reached if node.parent}
                reached = [
                    node
                    for node in records
                    if node.parent is not None
                    and (node.parent.path, node.parent.id) in parents
                    and (node.path, node.id) not in places
                ]
            elif path_step.type == "descendant_of":
                reached = [
                    node
                    for node in records
                    if any((above.path, above.id) in places for above in ancestors(node))
                ]
            elif path_step.type == "ancestor_of":
                reached = [above for node in reached for above in ancestors(node)]
            else:
                # derived_from: the provenance has the node as an input,
                # primary or secondary, alone or in a list.
                reached = []
                for node in records:
                    if node.provenance is None:
                        continue
                    inputs = [node.provenance.primary.node]
                    for used in node.provenance.secondary.values():
                        inputs += list(used) if isinstance(used, tuple) else [used]
                    if any(used and (used.path, used.id) in places for used in inputs):
                        reached.append(node)
            reached = [node for node in reached if made(node, path_step.steps, path_step.where)]
        return reached

    # 1. The primary selection selects one node for each job. Every node must be
    #    one that the primary node argument accepts.
    #    The engine refuses the job of another node, and not the run.
    jobs, excluded, blocked, refused = [], [], [], []
    for primary in gives(step.primary):
        # The exclude of the step. A node is not a candidate when one of the
        # conditions holds for it.
        out = False
        for condition in step.exclude:
            if isinstance(condition, WhenNodes):
                out = out or NodeRef(path=primary.path, id=primary.id) in condition.nodes
            else:
                out = out or all(holds(predicate, primary) for predicate in condition.where)
        if out:
            excluded.append((primary, f"the step excludes {primary.path}"))
            continue
        if primary.type != definition.primary.accepts.type:
            accepted = definition.primary.accepts.type
            reason = f"{definition.primary.name} accepts a {accepted}, "
            reason += f"and the selection gives the {primary.type} {primary.path}"
            refused.append((primary, reason))
            continue
        nodes = {definition.primary.name: primary}

        # 2. The arms, in order. The first arm that holds gives the parameters
        #    of the job. When no arm holds, the job takes the parameters of the
        #    step.
        parameters = step.parameters
        for arm in step.arms:
            if isinstance(arm.when, WhenNodes):
                arm_holds = NodeRef(path=primary.path, id=primary.id) in arm.when.nodes
            else:
                arm_holds = all(holds(predicate, primary) for predicate in arm.when.where)
            if arm_holds:
                parameters = arm.parameters
                break

        # 3. Each secondary selection selects exactly one node for the job, or a
        #    list for a node argument that takes many nodes. A selection with
        #    an anchor waits for the node of its anchor. A required node
        #    argument with no node gives a blocked candidate.
        why_blocked, why_refused = None, None
        waiting = list(step.secondary)
        while waiting and not why_blocked and not why_refused:
            name = waiting.pop(0)
            selection = step.secondary[name]
            if isinstance(selection, RelatedSelection):
                anchor = selection.anchor
                if anchor is not None and anchor not in nodes:
                    waiting.append(name)
                    continue
                start = primary if anchor is None else nodes[anchor]
                found = walk(start, selection.path) if start else []
            else:
                found = gives(selection)

            argument = definition.secondary[name]
            if len(found) > 1 and not argument.many:
                why_refused = f"{name} gets {len(found)} nodes for {primary.path}"
            elif not found and not argument.optional:
                why_blocked = f"{name} gets no node for {primary.path}"
            elif any(node.type != argument.accepts.type for node in found):
                why_refused = f"{name} accepts a {argument.accepts.type} for {primary.path}"
            elif argument.many:
                nodes[name] = sorted(found, key=lambda node: (node.path, node.id or ""))
            else:
                nodes[name] = found[0] if found else None

        # 4. The engine creates the job, or the candidate is blocked, or the
        #    engine refuses the job. The other jobs of the step do not change.
        if why_refused:
            refused.append((primary, why_refused))
        elif why_blocked:
            blocked.append((primary, why_blocked))
        else:
            jobs.append((nodes, parameters))
    return jobs, excluded, blocked, refused
