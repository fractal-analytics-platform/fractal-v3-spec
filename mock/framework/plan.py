"""The plan of the engine: the nodes to delete and the jobs to run.

The plan is a function on documents: the workflow, the task definitions, the
records, the hashes of the applied jobs, the list of each scan and the id of the
run. It opens no file and reads no state of a run. The records have the same shape for every OME-Zarr version, so one
file serves both. See ``docs/run.md``.

The mock reads a small part of a selection. A primary selection is a ``from``
with one ``equals`` or no ``where``. A secondary selection is a ``related`` with
the relations ``descendant_of`` and ``derived_from``, and no ``where``.

The mock waits for more jobs than an answer needs. An answer with one node for
a node argument that takes one node is final. Every other answer is final only
when each step that the selection names is closed.
"""

import hashlib
import json
from uuid import UUID

from fractal_spec.models.changeset.common import ProbeProvenance
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import JobNotMade, Plan, StepState
from fractal_spec.models.task.common import TaskDefinition
from fractal_spec.models.workflow.common import Workflow
from mock.framework.job import InvalidJob, make_job


def make_plan(
    workflow: Workflow,
    definitions: dict[str, TaskDefinition],
    run: UUID,
    dataset: DatasetRecord,
    records: list[NodeRecord],
    applied: set[str],
    lists: dict[str, set[str]],
) -> Plan:
    """The plan for ``records`` as they are now. ``definitions`` has
    one task definition for each task name, ``applied`` has the hash of each
    applied job, and ``lists`` has the hashes of the list of each scan, by the id
    of the scan."""
    by_place = {(record.path, record.id): record for record in records}

    # 1. The hash of the job of each node: the hash of its provenance, without
    #    the path and the id of each node. A node of a scan has the provenance
    #    of a probe, and the dataset has none.
    job_of = {}
    for record in records:
        if record.provenance is None or isinstance(record.provenance, ProbeProvenance):
            continue
        document = record.provenance.model_dump(mode="json")
        primary = document["primary"]
        document["primary"] = {"name": primary["name"], "node": primary["node"]}
        for name, used in document["secondary"].items():
            if isinstance(used, list):
                document["secondary"][name] = [{"node": one["node"]} for one in used]
            elif used is not None:
                document["secondary"][name] = {"node": used["node"]}
        text = json.dumps(document, sort_keys=True, separators=(",", ":"))
        job_of[record.hash] = hashlib.sha256(text.encode()).hexdigest()

    # 2. The nodes of each scan of the workflow: the nodes of its list. The
    #    provenance of a node names only the first scan that returned it, so the
    #    plan reads the list. A run starts no probe, so a scan is always closed.
    nodes_of, closed = {}, {}
    for scan in workflow.scans:
        listed = lists.get(scan.id, set())
        nodes_of[scan.id] = [record for record in records if record.hash in listed]
        closed[scan.id] = True
    in_a_list = set().union(*[lists.get(scan.id, set()) for scan in workflow.scans])

    # 3. The steps, in the order of the workflow. A selection names only earlier
    #    steps, so the nodes of each named step are known here.
    required = {}  # the hash of each job that the workflow requires, with its step
    not_final = set()  # the tasks of the steps that can still get a job
    jobs, blocked, refused, states = [], [], [], []
    for step in workflow.steps:
        definition = definitions[step.task.name]
        ready, exist, waiting, step_blocked, step_refused = 0, 0, 0, 0, 0

        # a. The candidates: the nodes that the primary selection selects. A new
        #    candidate can come while a step of the primary selection is open.
        candidates, named = [], []
        for entry in step.primary.from_:
            named.append(entry.scan if hasattr(entry, "scan") else entry.step)
            for node in nodes_of[named[-1]]:
                if entry.output is not None and node.output != entry.output:
                    continue
                where = step.primary.where
                if where and getattr(node.fractal, where.attribute) != where.value:
                    continue
                candidates.append(node)
        can_close = all(closed[one] for one in named)

        for candidate in candidates:
            place = NodeRef(path=candidate.path, id=candidate.id)
            nodes = {definition.primary.name: candidate}
            why_waiting, why_blocked, why_refused = None, None, None

            # b. Each secondary selection: a walk from the candidate. Each
            #    relation maps a set of nodes to a set of nodes, and keeps the
            #    nodes that its ``from`` gives.
            for name, selection in step.secondary.items():
                argument = definition.secondary[name]
                reached, named = [candidate], []
                for relation in selection.related:
                    hashes = {node.hash for node in reached}
                    places = {(node.path, node.id) for node in reached}
                    given = []
                    for entry in relation.from_:
                        named.append(entry.scan if hasattr(entry, "scan") else entry.step)
                        given += [
                            node
                            for node in nodes_of[named[-1]]
                            if entry.output is None or node.output == entry.output
                        ]
                    found = []
                    for node in given:
                        if relation.type == "descendant_of":
                            above = node
                            while above.parent is not None:
                                above = by_place[(above.parent.path, above.parent.id)]
                                if (above.path, above.id) in places:
                                    found.append(node)
                                    break
                        else:
                            # derived_from: the provenance has the node as an
                            # input, primary or secondary, alone or in a list.
                            inputs = [node.provenance.primary]
                            for used in node.provenance.secondary.values():
                                inputs += list(used) if isinstance(used, tuple) else [used]
                            if any(used and used.node in hashes for used in inputs):
                                found.append(node)
                    reached = found

                # c. The answer is final, or the candidate waits. See the rule
                #    of the mock at the top of this file.
                final = all(closed[one] for one in named)
                if len(reached) == 1 and not argument.many:
                    final = True
                if not final:
                    why_waiting = f"{name} is not final"
                elif len(reached) > 1 and not argument.many:
                    why_refused = f"{name} gets {len(reached)} nodes"
                elif not reached and not argument.optional:
                    why_blocked = f"{name} gets no node"
                elif argument.many:
                    nodes[name] = reached
                else:
                    nodes[name] = reached[0] if reached else None
                if why_waiting or why_blocked or why_refused:
                    break

            # d. The job, or the reason for no job. The engine refuses a job
            #    that the task definition does not allow, and a job with the
            #    hash of a job of an earlier step.
            job = None
            if not (why_waiting or why_blocked or why_refused):
                try:
                    job = make_job(
                        definition, step.task, run, step.id, dataset, nodes, step.parameters
                    )
                except InvalidJob as reason:
                    why_refused = str(reason)
            if job is not None and job.hash in required:
                why_refused = f"a job of {required[job.hash]} has the same hash"
            if why_waiting:
                waiting += 1
            elif why_blocked:
                step_blocked += 1
                blocked.append(JobNotMade(step=step.id, primary=place, text=why_blocked))
            elif why_refused:
                step_refused += 1
                refused.append(JobNotMade(step=step.id, primary=place, text=why_refused))
            else:
                required[job.hash] = step.id
                # The engine creates no job while an applied job with the same
                # hash exists.
                if job.hash in applied:
                    exist += 1
                else:
                    ready += 1
                    jobs.append(job)

        # e. The nodes of the step: the nodes of the jobs that the step requires.
        nodes_of[step.id] = [
            record for record in records if required.get(job_of.get(record.hash)) == step.id
        ]

        # f. The step is closed when each step that it names is closed, and each
        #    candidate has an applied job or a final reason for no job.
        closed[step.id] = can_close and waiting == 0 and ready == 0
        if waiting or not can_close:
            not_final.add(step.task.name)
        states.append(
            StepState(
                step=step.id,
                jobs=ready,
                exist=exist,
                waiting=waiting,
                blocked=step_blocked,
                refused=step_refused,
                closed=closed[step.id],
            )
        )

    # 4. The nodes that are not current. A node of a job is current when the
    #    workflow requires its job. The answer is not final while a step with
    #    the task of the node can still get a job. A node of a scan is current
    #    when the list of a scan of the workflow holds it.
    deletes = set()
    for record in records:
        if record.provenance is None:
            continue
        if isinstance(record.provenance, ProbeProvenance):
            if record.hash not in in_a_list:
                deletes.add((record.path, record.id))
        elif job_of[record.hash] not in required and record.provenance.task.name not in not_final:
            deletes.add((record.path, record.id))

    # 5. The engine follows the records: it deletes each node that a job created
    #    from a deleted node, each node inside a deleted node, and each other
    #    node of the job of a deleted node, until it finds no more.
    found_more = True
    while found_more:
        found_more = False
        gone = {by_place[place].hash for place in deletes}
        gone_jobs = {job_of[hash] for hash in gone if hash in job_of}
        for record in records:
            if record.provenance is None or (record.path, record.id) in deletes:
                continue
            inputs = []
            if not isinstance(record.provenance, ProbeProvenance):
                inputs = [record.provenance.primary]
                for used in record.provenance.secondary.values():
                    inputs += list(used) if isinstance(used, tuple) else [used]
            inside = (record.parent.path, record.parent.id) in deletes
            same_job = job_of.get(record.hash) in gone_jobs
            if inside or same_job or any(used and used.node in gone for used in inputs):
                deletes.add((record.path, record.id))
                found_more = True

    return Plan(
        deletes=[NodeRef(path=path, id=id) for path, id in sorted(deletes, key=str)],
        jobs=jobs,
        blocked=blocked,
        refused=refused,
        steps=states,
    )
