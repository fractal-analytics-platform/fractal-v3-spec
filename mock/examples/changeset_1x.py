"""The example script of the changeset chapter, for OME-Zarr 1.x.

The ``segment`` task creates a label of the image, on the dataset of the node
example. The label goes inside the well. The script shows the changeset that
the task returns and what the harness writes on the new node. Nothing lists
the label yet: see the apply example. See ``docs/changeset.md``.

    uv run python -m mock.examples.changeset_1x
"""

import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.changeset.v1x import JobResult1x
from fractal_spec.models.task.common import TaskRef
from mock.examples.node_1x import build
from mock.framework.harness_1x import run_job
from mock.framework.job import make_job
from mock.tasks.segment_1x import DEFINITION

OUT = Path(__file__).parent / "out" / "changeset_1x"


def run(root: str) -> JobResult1x:
    """Write the dataset in ``<root>/dataset`` and run one ``segment`` job on
    its image. Return the job result."""

    # 1. The dataset and its records. In 1.x the task receives the image and
    #    the collection that the label goes inside. Here it is the well.
    dataset, records = build(f"{root}/dataset")
    image = next(record for record in records if record.fractal.role == "image")
    well = next(record for record in records if record.fractal.role == "well")
    task = TaskRef(package="example-tasks", name="segment", version="1.0.0")
    run_id = uuid4()
    job = make_job(
        DEFINITION,
        task,
        run_id,
        "segment",
        dataset,
        {"image": image, "container": well},
        {"label_name": "nuclei"},
    )

    # 2. The harness runs the job. The task writes the label and returns one
    #    changeset. The harness writes three traits on the label. The provenance trait
    #    holds its hash.
    job_result = run_job(job, f"{root}/work")
    changeset = job_result.changesets[0]
    print("the changeset:")
    print(changeset.model_dump_json(indent=2, exclude_defaults=True))

    # 3. What the harness wrote on the new node: the traits of Fractal.
    document = json.loads(Path(f"{root}/dataset/{changeset.node.path}/zarr.json").read_text())
    print(f"on the new node, {changeset.node.path}:")
    for trait in document["attributes"]["ome"]["traits"]:
        if trait["type"].startswith("https://fractal.example.org/v3/"):
            print(json.dumps(trait, indent=2))
    print(f"the job result is in work/results/{job.run}/{job.job}.json")

    return job_result


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
