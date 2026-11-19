"""Make a job from a task definition and records."""

from pydantic import JsonValue

from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.task.common import Job, TaskDefinition, TaskRef


class InvalidJob(Exception):
    """The task definition does not allow this job."""


def make_job(
    definition: TaskDefinition,
    task: TaskRef,
    job: str,
    dataset: DatasetRecord,
    records: dict[str, NodeRecord],
    parameters: dict[str, JsonValue] | None = None,
) -> Job:
    """A job that runs the task on ``records`` of ``dataset``, one node record
    for each node argument, with ``parameters``. Raise ``InvalidJob`` when the task definition does
    not allow it."""
    version = dataset.ome_zarr_version
    if version != definition.ome_zarr_version:
        raise InvalidJob(f"this definition of {definition.name} is not for OME-Zarr {version}")
    for name in records.keys() - definition.nodes.keys():
        raise InvalidJob(f"{definition.name} has no node argument {name}")

    nodes: dict[str, NodeRef | None] = {}
    for name, argument in definition.nodes.items():
        record = records.get(name)
        if record is None:
            if not argument.optional:
                raise InvalidJob(f"{definition.name} needs a node for {name}")
            nodes[name] = None
        elif record.type != argument.accepts.type:
            raise InvalidJob(f"{name} accepts a {argument.accepts.type}, not a {record.type}")
        else:
            nodes[name] = NodeRef(path=record.path, id=record.id)
    return Job(
        job=job,
        ome_zarr_version=version,
        dataset=dataset.folder,
        task=task,
        command=definition.command,
        nodes=nodes,
        parameters=parameters or {},
    )
