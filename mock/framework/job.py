"""Create a job from a task definition and records."""

from uuid import UUID, uuid4

import jsonschema
from pydantic import JsonValue

from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.task.common import Job, PrimaryNode, TaskDefinition, TaskRef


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
    primary = PrimaryNode(name=name, node=NodeRef(path=record.path, id=record.id))

    secondary: dict[str, NodeRef | tuple[NodeRef, ...] | None] = {}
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
            secondary[name] = tuple(NodeRef(path=one.path, id=one.id) for one in given)
        elif isinstance(record, list):
            raise InvalidJob(f"{name} takes one node, not {len(record)}")
        elif record is None:
            if not argument.optional:
                raise InvalidJob(f"{definition.name} needs a node for {name}")
            secondary[name] = None
        elif record.type != argument.accepts.type:
            raise InvalidJob(f"{name} accepts a {argument.accepts.type}, not a {record.type}")
        else:
            secondary[name] = NodeRef(path=record.path, id=record.id)
    # The values of the parameters must follow the schema of the task
    # definition. The reason is the message of the schema. The engine fills no
    # default value.
    try:
        jsonschema.validate(parameters or {}, definition.parameters)
    except jsonschema.ValidationError as error:
        raise InvalidJob(f"the parameters of {definition.name}: {error.message}") from None

    # The engine creates the id of the job.
    return Job(
        run=run,
        job=uuid4(),
        step=step,
        ome_zarr_version=version,
        dataset=dataset.folder,
        task=task,
        command=definition.command,
        primary=primary,
        secondary=secondary,
        parameters=parameters or {},
    )
