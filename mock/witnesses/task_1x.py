"""The witness of the task chapter, for OME-Zarr 1.x.

The ``describe`` task runs on the dataset of the node witness. One job has a node for
the optional secondary node argument. One job does not, and sets a parameter. The
harness runs the task as a command-line program, and then refuses the job, because
the task created no node. Three more jobs are refused before they run, because the task
definition does not allow them. See ``docs/task.md``.

    uv run python -m mock.witnesses.task_1x
"""

import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.task.common import Job, TaskRef
from mock.framework.harness_1x import InvalidResult, run_job
from mock.framework.job import InvalidJob, make_job
from mock.tasks.describe_1x import DEFINITION
from mock.witnesses.node_1x import build

OUT = Path(__file__).parent / "out" / "task_1x"


def run(root: str) -> tuple[list[tuple[Job, dict, str]], list[str]]:
    """Write the dataset in ``<root>/dataset`` and run two jobs on its image.
    Return, for each job, the job, its task input and what the task printed.
    Return also why each of three other jobs is refused."""

    # 1. The dataset and its records. A later chapter selects nodes. Here the
    #    script takes the image and the well by their role.
    dataset, records = build(f"{root}/dataset")
    image = next(record for record in records if record.fractal.role == "image")
    well = next(record for record in records if record.fractal.role == "well")
    task = TaskRef(package="example-tasks", name="describe", version="1.0.0")
    run_id = uuid4()

    # 2. Two jobs, for two steps with the same task. The first has a node for the optional secondary node
    #    argument. The
    #    second does not, and sets a parameter.
    jobs = [
        make_job(DEFINITION, task, run_id, "describe", dataset, {"image": image, "well": well}),
        make_job(
            DEFINITION, task, run_id, "describe-2", dataset, {"image": image}, {"word": "picture"}
        ),
    ]

    # 3. The harness runs each job. It leaves the task input and the log in the
    #    folder of the job. Then the harness refuses the job: the task returns
    #    no changeset, and a task must return at least one.
    done = []
    for name, job in zip(["j1", "j2"], jobs, strict=True):
        try:
            run_job(job, f"{root}/work")
        except InvalidResult as error:
            refused = str(error)
        task_input = json.loads(Path(f"{root}/work/jobs/{job.job}/input.json").read_text())
        printed = Path(f"{root}/work/jobs/{job.job}/log.txt").read_text().strip()
        print(f"{name}: {job.command} <task input> <task output>")
        print(f"  task input: {json.dumps(task_input)}")
        print(f"  the task printed: {printed}")
        print(f"  refused after the task ran: {refused}")
        done.append((job, task_input, printed))

    # 4. Three jobs that the task definition does not allow: no node for the
    #    primary node argument, a node of the wrong type, and a name that is
    #    not a node argument.
    reasons = []
    for nodes in [{"well": well}, {"image": well}, {"image": image, "plate": well}]:
        try:
            make_job(DEFINITION, task, run_id, "describe", dataset, nodes)
        except InvalidJob as error:
            print(f"refused: {error}")
            reasons.append(str(error))

    return done, reasons


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
