"""The example script of the apply chapter, for OME-Zarr 1.x.

Three jobs of ``segment`` run on the dataset of the node example, one for each
image:

- ``j1`` creates a label. The apply lists the label, writes its node line and the
  job line of the job, and creates its node record.
- ``j2`` creates a label, and its job result says that the label goes inside a
  node that the dataset does not have. The label is the node of an exact output,
  so the apply refuses the changeset with the reason ``not_exact``.
- ``j3`` fails. It leaves no job result, so the apply does not read it.

See ``docs/apply.md``.

    uv run python -m mock.examples.apply_1x
"""

import hashlib
import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.apply.common import ApplyInput, ApplyResult, JobToApply
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord
from fractal_spec.models.task.common import PredictedNode, TaskRef
from mock.examples.node_1x import build
from mock.framework.apply_1x import apply_jobs
from mock.framework.harness_1x import TaskFailed, run_job
from mock.framework.job import make_job
from mock.tasks.segment_1x import DEFINITION

OUT = Path(__file__).parent / "out" / "apply_1x"


def run(root: str) -> tuple[DatasetRecord, ApplyInput, ApplyResult]:
    """Write the dataset in ``<root>/dataset``, run the three jobs, then apply
    them. Return the dataset record, the apply input and the apply result."""
    dataset, records = build(f"{root}/dataset")
    images = [record for record in records if record.fractal.role == "image"]
    well = next(record for record in records if record.fractal.role == "well")
    task = TaskRef(package="example-tasks", name="segment", version="1.0.0")
    run_id = uuid4()
    work = f"{root}/work"

    # 1. The three jobs, one for each image. For each job, the script also
    #    writes the node of the exact output ``label``, as a prediction states
    #    it: the filled templates, the node of ``in`` and the hash. The third
    #    job has a command that ends with an error.
    fails = DEFINITION.model_copy(
        update={"command": "python -c \"raise SystemExit('the task failed')\""}
    )
    jobs = []
    for image, definition in zip(images, [DEFINITION, DEFINITION, fails], strict=True):
        nodes = {"image": image, "container": well}
        job = make_job(
            definition, task, run_id, "segment", dataset, nodes, {"label_name": "nuclei"}
        )
        name, inside = f"{image.name}_nuclei", well.path
        path = f"{inside}/{name}.zarr"
        kind = "multiscale"
        text = json.dumps(
            {"job": job.hash, "output": "label", "key": None}, sort_keys=True, separators=(",", ":")
        )
        label = PredictedNode(
            type=kind,
            role="label",
            name=name,
            path=path,
            parent=NodeRef(path=inside),
            hash=hashlib.sha256(text.encode()).hexdigest(),
        )
        jobs.append(JobToApply(job=job, outputs={"label": label}))
    j1, j2, j3 = [one.job for one in jobs]

    # 2. j1 creates its label.
    run_job(j1, work)

    # 3. j2 creates its label. Then the script changes its job result directly,
    #    as if the task had named a node that is not in the dataset.
    run_job(j2, work)
    file = Path(work) / "results" / str(run_id) / f"{j2.job}.json"
    job_result = json.loads(file.read_text())
    job_result["changesets"][0]["parent"]["path"] = "nowhere"
    file.write_text(json.dumps(job_result, indent=2) + "\n")

    # 4. j3 fails: its command ends with an error. A job that fails leaves no
    #    job result.
    try:
        run_job(j3, work)
    except TaskFailed as error:
        print(f"j3 failed: {error}")

    # 5. The apply runs once, after the three jobs. It receives the apply input:
    #    the dataset record and, for each job, the job and the node of its exact
    #    output. It reads the job results that exist.
    apply_input = ApplyInput(dataset=dataset, jobs=jobs)
    result = apply_jobs(apply_input, work)

    # 6. What the apply did: the list on disk, the ledger, the new record, the
    #    job line and the refusal.
    collection = json.loads(Path(f"{dataset.folder}/{well.path}/collection.json").read_text())
    print(f"the well lists {[entry['name'] for entry in collection['ome']['nodes']]}")
    ledger = Path(dataset.folder) / "fractal" / "ledger.jsonl"
    print(f"the ledger has the lines {[json.loads(line)['line'] for line in ledger.open()]}")
    for record in result.records:
        print(f"new node record: {record.type} {record.path}, parent {record.parent.path}")
    for line in result.jobs:
        print(f"applied job: {line.hash[:12]}, with {len(line.nodes)} node")
    for refusal in result.refused:
        print(f"refused, {refusal.node.path}: {refusal.reason}, {refusal.text}")

    return dataset, apply_input, result


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
