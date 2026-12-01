"""The apply for OME-Zarr 1.x: list the new nodes of a step and create their
node records.

The apply runs once for a step, after every job of the step has ended, as one
process. 1.x lists every node in the same way, so the apply has one function
for every changeset. The function does three steps, in this order: check,
list, record. See ``docs/apply.md``.
"""

import json
import posixpath
from pathlib import Path
from uuid import UUID

from fractal_spec.models.apply.common import ApplyResult, Refusal
from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.changeset.v1x import Changeset1x, JobResult1x
from fractal_spec.models.node.db import DatasetRecord, NodeRecord


class Refused(Exception):
    """The apply does not accept this changeset. The message is the reason."""


def apply_step(
    dataset: DatasetRecord, records: list[NodeRecord], run: UUID, jobs: list[UUID]
) -> ApplyResult:
    """Apply the job results of one step to ``dataset``. ``run`` is the id of the
    run and ``jobs`` are the ids of the jobs of the step. ``records`` are the
    node records of the dataset before the step."""
    new_records = []
    refused = []

    # Read the job result of each job of the step that has one. A job that fails
    # has no job result. The order is the order of the primary nodes, by path and
    # then by id.
    folder = Path(dataset.folder) / "fractal" / "job-results" / str(run)
    job_results = [
        JobResult1x.model_validate_json((folder / f"{job}.json").read_text())
        for job in jobs
        if (folder / f"{job}.json").exists()
    ]
    job_results.sort(
        key=lambda job_result: (
            job_result.provenance.primary.node.path,
            job_result.provenance.primary.node.id or "",
        )
    )
    for job_result in job_results:
        # The provenance and the job mark are the same for every new node of the job.
        provenance = job_result.provenance
        job_mark = job_result.job_mark
        for change in job_result.changesets:
            known = [*records, *new_records]
            try:
                # One function for every changeset.
                record = apply_node(dataset, known, change, provenance, job_mark)
            except Refused as reason:
                # A refused changeset lists nothing. The apply continues.
                refused.append(
                    Refusal(
                        step=provenance.step,
                        primary=provenance.primary.node,
                        path=change.node.path,
                        reason=str(reason),
                    )
                )
            else:
                new_records.append(record)

    return ApplyResult(records=new_records, refused=refused)


def apply_node(
    dataset: DatasetRecord,
    known: list[NodeRecord],
    change: Changeset1x,
    provenance: Provenance,
    job_mark: JobMark,
) -> NodeRecord:
    """Check, list and record one new node. ``known`` are the node records of
    the dataset so far. ``provenance`` and ``job_mark`` are the ones of the job."""
    node = change.node

    # 1. Check. The new node can go inside any collection of the dataset. It
    #    must be on disk, with the id and the type that the changeset states,
    #    and must have no record yet. Here a new node is a Zarr group.
    if not any(r.path == change.inside.path and r.type == "collection" for r in known):
        raise Refused(f"{change.inside.path} is not a collection of the dataset")
    if any(r.path == node.path for r in known):
        raise Refused(f"{node.path} is a node of the dataset already")
    document = Path(dataset.folder) / node.path / "zarr.json"
    if not document.exists():
        raise Refused(f"{node.path} is not a node on disk")
    ome = json.loads(document.read_text())["attributes"]["ome"]
    if (ome["version"], ome["id"], ome["type"]) != ("1.0", node.id, node.type):
        raise Refused(f"{node.path} is not the 1.x {node.type} with the id {node.id}")

    # 2. List. The apply adds one entry to the ``nodes`` of the collection.
    #    The path of the entry is relative to the folder of the collection.
    #    The apply adds nothing when the collection has an entry with this id
    #    already, so the apply can run again.
    collection = Path(dataset.folder) / change.inside.path / "collection.json"
    entry = {
        "type": node.type,
        "id": node.id,
        "name": node.name,
        "path": {
            "type": "zarr",
            "format": "relative",
            "href": posixpath.relpath(node.path, change.inside.path),
        },
    }
    listing = json.loads(collection.read_text())
    if not any(listed["id"] == node.id for listed in listing["ome"]["nodes"]):
        listing["ome"]["nodes"].append(entry)
    collection.write_text(json.dumps(listing, indent=2) + "\n")

    # 3. Record. The changeset states the type and the Fractal trait. The
    #    parent is the collection.
    return NodeRecord(
        path=node.path,
        type=node.type,
        name=node.name or node.id,
        parent=change.inside,
        fractal=node.fractal,
        provenance=provenance,
        job_mark=job_mark,
    )
