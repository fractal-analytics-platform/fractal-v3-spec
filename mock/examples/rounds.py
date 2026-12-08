"""The example script of the run chapter: the plans of a run.

The script holds only records, so it serves every OME-Zarr version. It takes
the part of the loop, of the harness and of the apply: for each job of a plan,
it writes the node record that the job creates. It opens no file. Its loop
waits for every job of a plan before the apply.

A scan ``import`` returned two wells and three images. The workflow has three
steps: ``segment`` creates a label from each image, ``measure`` creates a table
from each image and its label, and ``well_table`` creates one table from the
tables of each well. The script does four runs.

- Run 1: ``segment`` fails on the image of the well ``B3``. The other jobs run.
  The job of ``measure`` for that image waits, and so do the jobs of
  ``well_table``. The run is incomplete.
- Run 2: the same workflow. The run starts the failed job again, and then the
  jobs that waited. The run is complete.
- Run 3: the same workflow. The run starts no job and deletes no node.
- Run 4: the user changes a parameter of ``segment``. The run deletes the labels
  and each node that a job created from them, and creates them again.

See ``docs/run.md``.

    uv run python -m mock.examples.rounds
"""

import hashlib
import json
from uuid import uuid4

from fractal_spec.models.changeset.common import (
    JobMark,
    JobProvenance,
    PrimaryHash,
    ProbeProvenance,
    ProvenanceNode,
)
from fractal_spec.models.node.common import FractalTrait, NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import Plan, StepCounts
from fractal_spec.models.task.common import TaskDefinition
from fractal_spec.models.workflow.common import Workflow
from mock.framework.plan import make_plan

IMAGE = {"type": "multiscale", "role": "image"}
DEFINITIONS = {
    "segment": TaskDefinition.model_validate(
        {
            "name": "segment",
            "command": "segment",
            "ome_zarr_version": "1.0",
            "primary": {"name": "image", "accepts": IMAGE, "writable": True},
            "parameters": {
                "type": "object",
                "required": ["label_name"],
                "properties": {"label_name": {"type": "string"}},
            },
            "outputs": {
                "label": {
                    "promise": "exact",
                    "type": "multiscale",
                    "role": "label",
                    "in": "image",
                    "name": "{label_name}",
                    "path": "{label_name}.zarr",
                }
            },
            "other_outputs": False,
        }
    ),
    "measure": TaskDefinition.model_validate(
        {
            "name": "measure",
            "command": "measure",
            "ome_zarr_version": "1.0",
            "primary": {"name": "image", "accepts": IMAGE, "writable": True},
            "secondary": {"label": {"accepts": {"type": "multiscale", "role": "label"}}},
            "parameters": {"type": "object"},
            "outputs": {
                "table": {
                    "promise": "exact",
                    "type": "table",
                    "role": "table",
                    "in": "image",
                    "name": "table",
                    "path": "table.zarr",
                }
            },
            "other_outputs": False,
        }
    ),
    "well_table": TaskDefinition.model_validate(
        {
            "name": "well_table",
            "command": "well_table",
            "ome_zarr_version": "1.0",
            "primary": {
                "name": "well",
                "accepts": {"type": "collection", "role": "well"},
                "writable": True,
            },
            "secondary": {"tables": {"accepts": {"type": "table"}, "many": True}},
            "parameters": {"type": "object"},
            "outputs": {
                "table": {
                    "promise": "exact",
                    "type": "table",
                    "role": "table",
                    "in": "well",
                    "name": "well_table",
                    "path": "well_table.zarr",
                }
            },
            "other_outputs": False,
        }
    ),
}

WORKFLOW = {
    "scans": [
        {
            "id": "import",
            "task": {"package": "example-tasks", "name": "import", "version": "1.0.0"},
            "parameters": {},
        }
    ],
    "steps": [
        {
            "id": "segment",
            "name": "Segment the nuclei",
            "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
            "parameters": {"label_name": "nuclei"},
            "primary": {
                "from": [{"scan": "import"}],
                "where": {"type": "equals", "attribute": "role", "value": "image"},
            },
        },
        {
            "id": "measure",
            "name": "Measure the nuclei",
            "task": {"package": "example-tasks", "name": "measure", "version": "1.0.0"},
            "parameters": {},
            "primary": {
                "from": [{"scan": "import"}],
                "where": {"type": "equals", "attribute": "role", "value": "image"},
            },
            "secondary": {
                "label": {
                    "related": [
                        {"type": "derived_from", "from": [{"step": "segment", "output": "label"}]}
                    ]
                }
            },
        },
        {
            "id": "well_table",
            "name": "One table for each well",
            "task": {"package": "example-tasks", "name": "well_table", "version": "1.0.0"},
            "parameters": {},
            "primary": {
                "from": [{"scan": "import"}],
                "where": {"type": "equals", "attribute": "role", "value": "well"},
            },
            "secondary": {
                "tables": {
                    "related": [
                        {"type": "descendant_of", "from": [{"step": "measure", "output": "table"}]}
                    ]
                }
            },
        },
    ],
}


def run() -> list[dict]:
    """Do the four runs. Return what each run did: its state, its counts, the
    hashes of the jobs that it started, and the node records that it deleted and
    created."""

    def hash_of(document):
        text = json.dumps(document, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode()).hexdigest()

    # 1. The records of the dataset, as a probe of the scan ``import`` left
    #    them: the dataset, two wells and three images. The hash of a node of a
    #    scan comes from the node itself.
    dataset = DatasetRecord(name="screen", folder="/data/screen", ome_zarr_version="1.0")
    probe = ProbeProvenance(
        scheme=1, scan="import", task=WORKFLOW["scans"][0]["task"], parameters={}
    )
    mark = JobMark(run=uuid4(), job=uuid4())
    root = hash_of({"dataset": True, "scheme": 1})
    records = [NodeRecord(path=".", type="collection", name="screen", hash=root)]
    for path, type_, role, parent in [
        ("A1", "collection", "well", "."),
        ("B3", "collection", "well", "."),
        ("A1/0.zarr", "multiscale", "image", "A1"),
        ("A1/1.zarr", "multiscale", "image", "A1"),
        ("B3/0.zarr", "multiscale", "image", "B3"),
    ]:
        name = path.split("/")[-1].removesuffix(".zarr")
        node = {"type": type_, "role": role, "name": name, "path": path, "value": None}
        records.append(
            NodeRecord(
                path=path,
                type=type_,
                name=name,
                parent=NodeRef(path=parent),
                fractal=FractalTrait(role=role),
                hash=hash_of({"scheme": 1, "node": node}),
                key=path,
                provenance=probe,
                job_mark=mark,
            )
        )
    applied = set()
    # The list of the scan: the hash of each node that its probe returned.
    lists = {"import": {record.hash for record in records[1:]}}

    # 2. The four runs. In run 1, the job of ``segment`` for the image of the
    #    well ``B3`` fails. In run 4, the workflow has a new parameter.
    changed = json.loads(json.dumps(WORKFLOW))
    changed["steps"][0]["parameters"] = {"label_name": "cells"}
    runs = []
    for number, document in [(1, WORKFLOW), (2, WORKFLOW), (3, WORKFLOW), (4, changed)]:
        workflow = Workflow.model_validate(document)
        run_id = uuid4()
        started, done, failed, deleted, created = [], [], [], [], []

        # 3. The loop: plan, delete, jobs, apply. The run ends when the plan
        #    holds no delete and no job that the loop can start.
        while True:
            plan = make_plan(workflow, DEFINITIONS, run_id, dataset, records, applied, lists)
            assert Plan.model_validate_json(plan.model_dump_json()) == plan
            # A failed job is in the next plan again. The loop starts a job with
            # one hash only one time in a run.
            jobs = [job for job in plan.jobs if job.hash not in started]
            if not plan.deletes and not jobs:
                break

            # a. The delete: the node records go, and so does each applied job
            #    with a node that the delete removed.
            places = {(node.path, node.id) for node in plan.deletes}
            for record in [one for one in records if (one.path, one.id) in places]:
                deleted.append(record)
                records.remove(record)
                document = record.provenance.model_dump(mode="json")
                primary = document["primary"]
                document["primary"] = {"name": primary["name"], "node": primary["node"]}
                for name, used in document["secondary"].items():
                    if isinstance(used, list):
                        document["secondary"][name] = [{"node": one["node"]} for one in used]
                    elif used is not None:
                        document["secondary"][name] = {"node": used["node"]}
                text = json.dumps(document, sort_keys=True, separators=(",", ":"))
                applied.discard(hashlib.sha256(text.encode()).hexdigest())

            # b. The jobs and the apply. Each task has one exact output, so a
            #    job creates one node, inside its primary node. The hash of the
            #    node is the hash of the job, the output and no path key.
            by_place = {(record.path, record.id): record for record in records}
            for job in jobs:
                started.append(job.hash)
                if number == 1 and job.step == "segment" and job.primary.node.path == "B3/0.zarr":
                    failed.append(job.step)
                    continue
                (output, declared) = next(iter(DEFINITIONS[job.task.name].outputs.items()))
                name = declared.name.format(**job.parameters)
                path = f"{job.primary.node.path}/{declared.path.format(**job.parameters)}"
                secondary = {}
                for argument, nodes in job.secondary.items():
                    if isinstance(nodes, tuple):
                        secondary[argument] = [
                            ProvenanceNode(node=node.hash, path=node.path, id=node.id)
                            for node in nodes
                        ]
                    else:
                        secondary[argument] = ProvenanceNode(
                            node=nodes.hash, path=nodes.path, id=nodes.id
                        )
                primary = by_place[(job.primary.node.path, job.primary.node.id)]
                records.append(
                    NodeRecord(
                        path=path,
                        type=declared.type,
                        name=name,
                        parent=NodeRef(path=job.primary.node.path, id=job.primary.node.id),
                        fractal=FractalTrait(role=declared.role),
                        hash=hash_of({"job": job.hash, "output": output, "key": None}),
                        output=output,
                        provenance=JobProvenance(
                            scheme=1,
                            task=job.task,
                            parameters=job.parameters,
                            primary=PrimaryHash(
                                name=job.primary.name,
                                node=primary.hash,
                                path=primary.path,
                                id=primary.id,
                            ),
                            secondary=secondary,
                        ),
                        job_mark=JobMark(run=job.run, job=job.job),
                    )
                )
                applied.add(job.hash)
                done.append(job.step)
                created.append(records[-1])

        # 4. The end of the run. The run is complete when every step is closed
        #    in the last plan. The counts of a step hold what the jobs of the
        #    run did, and the state of the step in the last plan.
        state = "complete" if all(step.closed for step in plan.steps) else "incomplete"
        counts = [
            StepCounts(
                step=step.step,
                done=done.count(step.step),
                failed=failed.count(step.step),
                refused_changesets=0,
                exist=step.exist,
                waiting=step.waiting,
                blocked=step.blocked,
                refused=step.refused,
                closed=step.closed,
            )
            for step in plan.steps
        ]
        runs.append(
            {
                "state": state,
                "counts": counts,
                "started": started,
                "deleted": deleted,
                "created": created,
            }
        )
        print(f"run {number}: {state}, {len(deleted)} deleted")
        for one in counts:
            print(
                f"  {one.step}: {one.done} done, {one.failed} failed, {one.exist} exist, "
                f"{one.waiting} waiting, closed {one.closed}"
            )
    return runs


if __name__ == "__main__":
    run()
