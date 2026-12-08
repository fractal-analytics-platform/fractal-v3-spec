"""Create a job from a task definition and records."""

import hashlib
import json
from uuid import UUID, uuid4

import jsonschema
from pydantic import JsonValue

from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.task.common import Job, JobNode, PrimaryNode, TaskDefinition, TaskRef


class InvalidJob(Exception):
    """The task definition does not allow this job."""


def make_job(
    definition: TaskDefinition,
    task: TaskRef,
    run: UUID,
    step: str,
    dataset: DatasetRecord,
    records: dict[str, NodeRecord | list[NodeRecord]],
    parameters: dict[str, JsonValue] | None = None,
) -> Job:
    """A job of the run ``run`` and of the step ``step`` that runs the task on ``records`` of ``dataset``, one node record
    for each node argument and a list of them for one that takes many nodes, with ``parameters``. Raise ``InvalidJob`` when the task definition does
    not allow it."""
    version = dataset.ome_zarr_version
    if version != definition.ome_zarr_version:
        raise InvalidJob(f"this definition of {definition.name} is not for OME-Zarr {version}")
    for name in records.keys() - {definition.primary.name} - definition.secondary.keys():
        raise InvalidJob(f"{definition.name} has no node argument {name}")

    name, accepts = definition.primary.name, definition.primary.accepts
    record = records.get(name)
    if record is None:
        raise InvalidJob(f"{definition.name} needs a node for {name}")
    if record.type != accepts.type:
        raise InvalidJob(f"{name} accepts a {accepts.type}, not a {record.type}")
    # The job holds the node reference, the hash and the value of each node, so
    # that the harness reads no record.
    primary = PrimaryNode(
        name=name,
        node=JobNode(path=record.path, id=record.id, hash=record.hash, value=record.value),
    )

    secondary: dict[str, JobNode | tuple[JobNode, ...] | None] = {}
    for name, argument in definition.secondary.items():
        record = records.get(name)
        if argument.many:
            # A list of nodes, in the order of the paths and then of the ids.
            given = sorted(record or [], key=lambda one: (one.path, one.id or ""))
            if not given and not argument.optional:
                raise InvalidJob(f"{definition.name} needs a node for {name}")
            for one in given:
                if one.type != argument.accepts.type:
                    raise InvalidJob(f"{name} accepts a {argument.accepts.type}, not a {one.type}")
            secondary[name] = tuple(
                JobNode(path=one.path, id=one.id, hash=one.hash, value=one.value) for one in given
            )
        elif isinstance(record, list):
            raise InvalidJob(f"{name} takes one node, not {len(record)}")
        elif record is None:
            if not argument.optional:
                raise InvalidJob(f"{definition.name} needs a node for {name}")
            secondary[name] = None
        elif record.type != argument.accepts.type:
            raise InvalidJob(f"{name} accepts a {argument.accepts.type}, not a {record.type}")
        else:
            secondary[name] = JobNode(
                path=record.path, id=record.id, hash=record.hash, value=record.value
            )
    # The values of the parameters must follow the schema of the task
    # definition. The reason is the message of the schema. The engine fills no
    # default value.
    try:
        jsonschema.validate(parameters or {}, definition.parameters)
    except jsonschema.ValidationError as error:
        raise InvalidJob(f"the parameters of {definition.name}: {error.message}") from None

    # The hash of the job is the hash of the provenance of its nodes: the task,
    # the parameters and the hash of each node. The path and the id of a node
    # are not in the hash. See ``docs/node.md``.
    hashes: dict[str, dict | list[dict] | None] = {}
    for name in secondary:
        record = records.get(name)
        if isinstance(record, list):
            given = sorted(record, key=lambda one: (one.path, one.id or ""))
            hashes[name] = [{"node": one.hash} for one in given]
        else:
            hashes[name] = {"node": record.hash} if record else None
    provenance = {
        "scheme": 1,
        "task": task.model_dump(),
        "parameters": parameters or {},
        "primary": {"name": primary.name, "node": records[primary.name].hash},
        "secondary": hashes,
    }
    text = json.dumps(provenance, sort_keys=True, separators=(",", ":"))

    # The engine creates the id of the job.
    return Job(
        run=run,
        job=uuid4(),
        hash=hashlib.sha256(text.encode()).hexdigest(),
        step=step,
        ome_zarr_version=version,
        dataset_folder=dataset.folder,
        task=task,
        command=definition.command,
        exact=[name for name, output in definition.outputs.items() if output.promise == "exact"],
        primary=primary,
        secondary=secondary,
        parameters=parameters or {},
    )
