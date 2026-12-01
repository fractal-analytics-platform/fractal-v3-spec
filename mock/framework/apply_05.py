"""The apply for OME-Zarr 0.5: list the new nodes of a step and create their
node records.

The apply runs once for a step, after every job of the step has ended, as one
process. 0.5 lists each role in its own way, so the apply has one function for
each type of changeset. Each function does three steps, in this order: check,
list, record. See ``docs/apply.md``. The specification has one 0.5 rule so far,
for ``add_label``.
"""

import json
from pathlib import Path
from uuid import UUID

from fractal_spec.models.apply.common import ApplyResult, Refusal
from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.changeset.v0x import Changeset0x, JobResult0x
from fractal_spec.models.node.common import FractalTrait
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
        JobResult0x.model_validate_json((folder / f"{job}.json").read_text())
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
                # One function for each type of changeset. The list is closed.
                if change.type == "add_label":
                    record = apply_label(dataset, known, change, provenance, job_mark)
                else:
                    raise Refused(f"the apply has no rule for {change.type}")
            except Refused as reason:
                # A refused changeset lists nothing. The apply continues.
                refused.append(
                    Refusal(
                        step=provenance.step,
                        primary=provenance.primary.node,
                        path=change.path,
                        reason=str(reason),
                    )
                )
            else:
                new_records.append(record)

    return ApplyResult(records=new_records, refused=refused)


def apply_label(
    dataset: DatasetRecord,
    known: list[NodeRecord],
    change: Changeset0x,
    provenance: Provenance,
    job_mark: JobMark,
) -> NodeRecord:
    """Check, list and record one new label. ``known`` are the node records of
    the dataset so far. ``provenance`` and ``job_mark`` are the ones of the job."""

    # 1. Check. A label goes inside its image, in <image>/labels/<name>. The
    #    label must be on disk, as a 0.5 label, and must have no record yet.
    if not any(r.path == change.inside.path and r.type == "image" for r in known):
        raise Refused(f"{change.inside.path} is not an image of the dataset")
    if change.path != f"{change.inside.path}/labels/{change.name}":
        raise Refused(f"{change.path} is not <image>/labels/<name>")
    if any(r.path == change.path for r in known):
        raise Refused(f"{change.path} is a node of the dataset already")
    label = Path(dataset.folder) / change.path / "zarr.json"
    if not label.exists():
        raise Refused(f"{change.path} is not a node on disk")
    ome = json.loads(label.read_text())["attributes"]["ome"]
    if ome["version"] != "0.5" or "image-label" not in ome:
        raise Refused(f"{change.path} is not a 0.5 label")

    # 2. List. The list of the labels of an image is the group <image>/labels.
    #    The apply creates the group for the first label, and adds the name of
    #    the label to it. The apply adds nothing when the list has the name
    #    already, so the apply can run again.
    labels = Path(dataset.folder) / change.inside.path / "labels" / "zarr.json"
    if labels.exists():
        group = json.loads(labels.read_text())
    else:
        group = {
            "zarr_format": 3,
            "node_type": "group",
            "attributes": {"ome": {"version": "0.5", "labels": []}},
        }
    if change.name not in group["attributes"]["ome"]["labels"]:
        group["attributes"]["ome"]["labels"].append(change.name)
    labels.write_text(json.dumps(group, indent=2) + "\n")

    # 3. Record. A 0.5 changeset has no type and no Fractal trait: the role
    #    gives both. The parent is the image.
    return NodeRecord(
        path=change.path,
        type="label",
        name=change.name,
        parent=change.inside,
        fractal=FractalTrait(role="label"),
        provenance=provenance,
        job_mark=job_mark,
    )
