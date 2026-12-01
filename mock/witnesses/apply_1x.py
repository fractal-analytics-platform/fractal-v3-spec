"""The witness of the apply chapter, for OME-Zarr 1.x.

The three jobs of one step run on the dataset of the node witness, one for
each image:

- ``j1`` creates a label. The apply lists the label and creates its node record.
- ``j2`` creates a label, and its job result says that the label goes inside a
  collection that the dataset does not have. The apply refuses its changeset.
- ``j3`` fails. It leaves no job result, so the apply does not see it.

See ``docs/apply.md``.

    uv run python -m mock.witnesses.apply_1x
"""

import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.apply.common import ApplyResult
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.task.common import TaskRef
from mock.framework.apply_1x import apply_step
from mock.framework.harness_1x import TaskFailed, run_job
from mock.framework.job import make_job
from mock.tasks.segment_1x import DEFINITION
from mock.witnesses.node_1x import build

OUT = Path(__file__).parent / "out" / "apply_1x"


def run(root: str) -> tuple[DatasetRecord, list[NodeRecord], ApplyResult]:
    """Write the dataset in ``<root>/dataset``, run the three jobs of the step,
    then apply the step. Return the dataset record, the node records before
    the step, and the apply result."""
    dataset, records = build(f"{root}/dataset")
    first, second, third = [record for record in records if record.fractal.role == "image"]
    well = next(record for record in records if record.fractal.role == "well")
    task = TaskRef(package="example-tasks", name="segment", version="1.0.0")
    run_id = uuid4()
    work = f"{root}/work"

    # 1. j1, the job of the first image, creates the label ``nuclei``.
    j1 = make_job(DEFINITION, task, run_id, "segment", dataset, {"image": first, "container": well})
    run_job(j1, work)

    # 2. j2, the job of the second image, creates its label ``nuclei``. Then the
    #    script changes its job result directly on disk, as if the task had named a
    #    collection that is not in the dataset.
    j2 = make_job(
        DEFINITION, task, run_id, "segment", dataset, {"image": second, "container": well}
    )
    run_job(j2, work)
    file = Path(dataset.folder) / "fractal/job-results" / str(run_id) / f"{j2.job}.json"
    job_result = json.loads(file.read_text())
    job_result["changesets"][0]["inside"]["path"] = "nowhere"
    file.write_text(json.dumps(job_result, indent=2) + "\n")

    # 3. j3, the job of the third image, fails: its command ends with an error.
    #    A job that fails leaves no job result.
    fails = DEFINITION.model_copy(
        update={"command": "python -c \"raise SystemExit('the task failed')\""}
    )
    j3 = make_job(fails, task, run_id, "segment", dataset, {"image": third, "container": well})
    try:
        run_job(j3, work)
    except TaskFailed as error:
        print(f"j3 failed: {error}")

    # 4. The apply runs once, after the jobs of the step. It receives the id of
    #    the run and the ids of the three jobs, and reads the job results that
    #    exist.
    result = apply_step(dataset, records, run_id, [j1.job, j2.job, j3.job])

    # 5. What the apply did: the list on disk, the new record, the refusal.
    collection = json.loads(Path(f"{dataset.folder}/{well.path}/collection.json").read_text())
    print(f"the well lists {[entry['name'] for entry in collection['ome']['nodes']]}")
    for record in result.records:
        print(f"new node record: {record.type} {record.path}, parent {record.parent.path}")
    for refusal in result.refused:
        print(f"refused, {refusal.step} on {refusal.primary.path}: {refusal.reason}")

    return dataset, records, result


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
