"""The harness for OME-Zarr 1.x: what runs the task of one job.

The harness and the task are two processes. They exchange two JSON documents:
the task input, which the harness writes, and the task output, which the task
writes. The body of ``run_job`` is in the order of ``docs/task.md`` and
``docs/changeset.md``.
"""

import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath

from pydantic import ValidationError

from fractal_spec.models.changeset.common import (
    JobMark,
    JobProvenance,
    PrimaryHash,
    ProbeProvenance,
    ProvenanceNode,
)
from fractal_spec.models.changeset.v1x import (
    FRACTAL_JOB_MARK,
    FRACTAL_PROVENANCE,
    JobMarkTrait1x,
    JobResult1x,
    ProvenanceTrait1x,
    TaskOutput1x,
)
from fractal_spec.models.node.common import ResolvedNodeRef
from fractal_spec.models.node.v1x import FRACTAL_EXTENSION, FRACTAL_TRAIT, FractalTrait1x
from fractal_spec.models.task.common import (
    Job,
    ProbeJob,
    ResolvedPrimaryNode,
    ScanInput,
    TaskInput,
)


class TaskFailed(Exception):
    """The command of the task ended with an error."""


class InvalidResult(Exception):
    """The task output is not the changesets of the job."""


def run_job(job: Job, work: str) -> JobResult1x:
    """Run the task of ``job``. The task input, the task output and the log go in
    ``<work>/jobs/<id of the job>``, and the job result goes in
    ``<work>/results``, because no page defines a place for these files."""

    # 1. Write the task input: a resolved node reference for the primary node
    #    argument and for each secondary one, and the values of the parameters.
    #    A resolved node reference is the node reference, the folder of the
    #    dataset, and the two joined. An auxiliary node also has its value.
    node = job.primary.node
    primary = ResolvedPrimaryNode(
        name=job.primary.name,
        node=ResolvedNodeRef(
            path=node.path,
            id=node.id,
            dataset_folder=job.dataset_folder,
            absolute_path=str(PurePosixPath(job.dataset_folder) / node.path),
            value=node.value,
        ),
    )
    secondary = {}
    for name, node in job.secondary.items():
        if node is None:
            secondary[name] = None
        elif isinstance(node, tuple):
            # A node argument that takes many nodes has a list.
            secondary[name] = [
                ResolvedNodeRef(
                    path=one.path,
                    id=one.id,
                    dataset_folder=job.dataset_folder,
                    absolute_path=str(PurePosixPath(job.dataset_folder) / one.path),
                    value=one.value,
                )
                for one in node
            ]
        else:
            secondary[name] = ResolvedNodeRef(
                path=node.path,
                id=node.id,
                dataset_folder=job.dataset_folder,
                absolute_path=str(PurePosixPath(job.dataset_folder) / node.path),
                value=node.value,
            )
    task_input = TaskInput(primary=primary, secondary=secondary, parameters=job.parameters)

    folder = Path(work) / "jobs" / str(job.job)
    folder.mkdir(parents=True, exist_ok=True)
    input_file = folder / "input.json"
    output_file = folder / "output.json"
    log_file = folder / "log.txt"
    input_file.write_text(task_input.model_dump_json(indent=2) + "\n")

    # 2. Run the command of the task with two more arguments: the file of the
    #    task input and the file of the task output. Here the command runs in
    #    the environment of the harness. What the task prints goes in the log.
    command = [*shlex.split(job.command), str(input_file), str(output_file)]
    environment = {**os.environ, "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"}
    with open(log_file, "w") as log:
        done = subprocess.run(
            command, stdout=log, stderr=subprocess.STDOUT, env=environment, check=False
        )
    if done.returncode != 0:
        raise TaskFailed(f"{job.task.name} ended with the code {done.returncode}: see {log_file}")

    # 3. Read the task output. It must hold 1.x changesets.
    try:
        task_output = TaskOutput1x.model_validate_json(output_file.read_text())
    except (FileNotFoundError, ValidationError):
        raise InvalidResult(f"{job.task.name} gave no valid 1.x task output") from None
    #    A task with no exact output can return no changeset. The apply checks
    #    each exact output, and not the harness.

    # 4. Write three traits on each new node: the Fractal trait, which the task
    #    stated in the changeset, the provenance trait and the job mark trait.
    #    The provenance is the job, so it is the same for every new node. The
    #    provenance trait also holds the hash, the output and the path key of
    #    the node. The three types are custom types, so the document names the
    #    Fractal extension.
    #    Here a new node is a Zarr group. A new collection would have its
    #    document in ``collection.json``.
    #    The provenance names each node of the job by its hash, and the job
    #    holds each hash. Beside each hash, the harness writes the node
    #    reference of the node, for a person who reads the document. The hash
    #    of the provenance without each ``path`` and ``id`` is the hash of the
    #    job.
    nodes = {}
    for name, node in job.secondary.items():
        if node is None:
            nodes[name] = None
        elif isinstance(node, tuple):
            nodes[name] = [
                ProvenanceNode(node=one.hash, path=one.path, id=one.id) for one in node
            ]
        else:
            nodes[name] = ProvenanceNode(node=node.hash, path=node.path, id=node.id)
    provenance = JobProvenance(
        scheme=1,
        task=job.task,
        parameters=job.parameters,
        primary=PrimaryHash(
            name=job.primary.name,
            node=job.primary.node.hash,
            path=job.primary.node.path,
            id=job.primary.node.id,
        ),
        secondary=nodes,
    )
    # The job mark is the id of the run and the id of the job. It is apart from
    # the provenance, because the engine compares no id of a run or of a job.
    job_mark = JobMark(run=job.run, job=job.job)
    for change in task_output.changesets:
        #    An auxiliary node has no folder, so the harness writes nothing for it.
        if change.type == "add_value":
            continue
        file = Path(job.dataset_folder) / change.node.path / "zarr.json"
        if not file.exists():
            raise InvalidResult(f"{job.task.name} did not write the node {change.node.path}")
        #    The hash of the node: the hash of the job, the output and the path
        #    key. The path key is the path, and it is empty for an exact output.
        key = None if change.output in job.exact else change.node.path
        node = {"job": job.hash, "output": change.output, "key": key}
        text = json.dumps(node, sort_keys=True, separators=(",", ":"))
        node_hash = hashlib.sha256(text.encode()).hexdigest()
        fractal_trait = FractalTrait1x(type=FRACTAL_TRAIT, **change.node.fractal.model_dump())
        provenance_trait = ProvenanceTrait1x(
            type=FRACTAL_PROVENANCE,
            hash=node_hash,
            output=change.output,
            key=key,
            provenance=provenance,
        )
        job_mark_trait = JobMarkTrait1x(type=FRACTAL_JOB_MARK, **job_mark.model_dump())
        document = json.loads(file.read_text())
        ome = document["attributes"]["ome"]
        ome.setdefault("traits", [])
        #    The harness changes no document that already holds a hash.
        if any(trait["type"] == FRACTAL_PROVENANCE for trait in ome["traits"]):
            continue
        ome["traits"].append(fractal_trait.model_dump())
        ome["traits"].append(provenance_trait.model_dump(mode="json"))
        ome["traits"].append(job_mark_trait.model_dump(mode="json"))
        ome["extensionManifest"] = [
            {
                "id": FRACTAL_EXTENSION,
                "version": "1.0",
                "name": "Fractal",
                "schemas": [
                    {
                        "type": "jsonschema",
                        "url": f"{FRACTAL_EXTENSION}fractal-trait-1x.schema.json",
                    },
                    {
                        "type": "jsonschema",
                        "url": f"{FRACTAL_EXTENSION}provenance-trait-1x.schema.json",
                    },
                    {
                        "type": "jsonschema",
                        "url": f"{FRACTAL_EXTENSION}job-mark-trait-1x.schema.json",
                    },
                ],
            }
        ]
        file.write_text(json.dumps(document, indent=2) + "\n")

    # 5. Return the job result: the job mark, the provenance and the changesets, in
    #    one document.
    #    The apply finds it from the id of the run and the id of the job. Here
    #    the place of the file is <work>/results/<id of the run>/<id of the job>.json
    job_result = JobResult1x(
        job_mark=job_mark, provenance=provenance, changesets=task_output.changesets
    )
    folder = Path(work) / "results" / str(job.run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{job.job}.json").write_text(job_result.model_dump_json(indent=2) + "\n")
    return job_result


def run_probe(job: ProbeJob, work: str) -> JobResult1x:
    """Run the scan task of ``job``, the job of a probe. The files go in the same
    places as the files of ``run_job``. See ``docs/scan.md``."""

    # 1. Write the scan input: the folder of the dataset and the values of the
    #    parameters. A scan task takes no node.
    scan_input = ScanInput(dataset_folder=job.dataset_folder, parameters=job.parameters)
    folder = Path(work) / "jobs" / str(job.job)
    folder.mkdir(parents=True, exist_ok=True)
    input_file = folder / "input.json"
    output_file = folder / "output.json"
    log_file = folder / "log.txt"
    input_file.write_text(scan_input.model_dump_json(indent=2) + "\n")

    # 2. Run the command of the scan task with two more arguments: the file of
    #    the scan input and the file of the task output.
    command = [*shlex.split(job.command), str(input_file), str(output_file)]
    environment = {**os.environ, "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"}
    with open(log_file, "w") as log:
        done = subprocess.run(
            command, stdout=log, stderr=subprocess.STDOUT, env=environment, check=False
        )
    if done.returncode != 0:
        raise TaskFailed(f"{job.task.name} ended with the code {done.returncode}: see {log_file}")

    # 3. Read the task output. A scan task that sees nothing returns no
    #    changeset.
    try:
        task_output = TaskOutput1x.model_validate_json(output_file.read_text())
    except (FileNotFoundError, ValidationError):
        raise InvalidResult(f"{job.task.name} gave no valid task output") from None

    # 4. The harness writes nothing on disk for an auxiliary node. The scan task
    #    of the mock returns only auxiliary nodes, so this step is empty here.
    for change in task_output.changesets:
        if change.type != "add_value":
            raise InvalidResult("the harness of the mock writes on no node of a probe")

    # 5. Return the job result. The provenance of a probe names the scan, and no
    #    node. The id of the run in the job mark is the id of the scan request.
    provenance = ProbeProvenance(scheme=1, scan=job.scan, task=job.task, parameters=job.parameters)
    job_mark = JobMark(run=job.run, job=job.job)
    job_result = JobResult1x(
        job_mark=job_mark, provenance=provenance, changesets=task_output.changesets
    )
    folder = Path(work) / "results" / str(job.run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{job.job}.json").write_text(job_result.model_dump_json(indent=2) + "\n")
    return job_result
