"""The changeset shapes that every version shares."""

from typing import Literal
from uuid import UUID

from pydantic import Field, JsonValue

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import Hash
from fractal_spec.models.task.common import TaskRef


class PrimaryHash(Model):
    """The node of the primary node argument, in a provenance."""

    name: str
    """The name of the primary node argument."""

    node: Hash
    """The hash of the node."""


class Provenance(Model):
    """The provenance of a node: the task that created the node, with its
    parameters and the hashes of its inputs. Every new node of a job has the same
    provenance."""

    scheme: Literal[1]
    """The version of the rules of the hash."""

    task: TaskRef
    """The task that created the node."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the job."""

    primary: PrimaryHash
    """The node of the primary node argument of the job."""

    secondary: dict[str, Hash | tuple[Hash, ...] | None] = Field(default_factory=dict)
    """The hash, or the list of hashes, of the node of each secondary node
    argument of the job, by name. A list has the order of the task input."""


class JobMark(Model):
    """The job mark of a node: the id of the run and the id of the job that created
    the node. The framework compares the two ids with nothing."""

    run: UUID
    """The id of the run."""

    job: UUID
    """The id of the job."""
