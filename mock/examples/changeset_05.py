"""The example script of the changeset chapter, for OME-Zarr 0.5.

The ``segment`` task creates a label of the image, on the dataset of the node
example. The label goes inside the image. The script shows the changeset that
the task returns and what the harness writes on the new node. Nothing lists
the label yet: see the apply example. See ``docs/changeset.md``.

    uv run python -m mock.examples.changeset_05
"""

import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.changeset.v0x import JobResult0x
from fractal_spec.models.task.common import TaskRef
from mock.examples.node_05 import build
from mock.framework.harness_05 import run_job
from mock.framework.job import make_job
from mock.tasks.segment_05 import DEFINITION

OUT = Path(__file__).parent / "out" / "changeset_05"


def run(root: str) -> JobResult0x:
    """Write the dataset in ``<root>/dataset`` and run one ``segment`` job on
    its image. Return the job result."""

    # 1. The dataset and its records. In 0.5 the task receives the image only.
    dataset, records = build(f"{root}/dataset")
    image = next(record for record in records if record.fractal.role == "image")
    task = TaskRef(package="example-tasks", name="segment", version="1.0.0")
    run_id = uuid4()
    job = make_job(
        DEFINITION, task, run_id, "segment", dataset, {"image": image}, {"label_name": "nuclei"}
    )

    # 2. The harness runs the job. The task writes the label and returns one
    #    changeset. The harness writes the Fractal block on the label, with its hash.
    job_result = run_job(job, f"{root}/work")
    changeset = job_result.changesets[0]
    print("the changeset:")
    print(changeset.model_dump_json(indent=2, exclude_defaults=True))

    # 3. What the harness wrote on the new node: the key ``fractal``.
    document = json.loads(Path(f"{root}/dataset/{changeset.path}/zarr.json").read_text())
    print(f"on the new node, {changeset.path}:")
    print(json.dumps(document["attributes"]["fractal"], indent=2))
    print(f"the job result is in work/results/{job.run}/{job.job}.json")

    return job_result


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
