"""The changeset shapes of a 0.x dataset only.

A 0.x changeset has one type for each role, because 0.x lists each role in its
own way. The Fractal block is what the harness writes on a new 0.x node.
"""

from typing import Literal

from pydantic import Field

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.node.common import FractalTrait, Kept, NodeRef
from fractal_spec.models.node.v0x import Role0x


class Changeset0x(Model):
    """A 0.x changeset: the task made one node with a 0.x role."""

    type: Literal["add_image", "add_label", "add_table"]
    """What the new node is. The role is the type without ``add_``."""

    name: str
    """The name of the new node."""

    path: str
    """The folder where the task wrote the new node, relative to the dataset."""

    inside: NodeRef
    """The node that the new node goes inside: the well of an image, the image
    of a label or of a table."""


class TaskOutput0x(Model):
    """The task output of a task on a 0.x dataset: the document that the task
    writes for the harness."""

    changesets: tuple[Changeset0x, ...] = Field(min_length=1)
    """One changeset for each new node, and at least one."""

    warnings: tuple[str, ...] = ()
    """The warnings of the task, each a text for a person."""


class JobResult0x(Model):
    """The job result of a job on a 0.x dataset: the job mark, the provenance
    and the changesets. It holds no absolute folder."""

    job_mark: JobMark
    """The job mark that the harness wrote on each new node of the job."""

    provenance: Provenance
    """The provenance that the harness wrote on each new node of the job."""

    changesets: tuple[Changeset0x, ...] = Field(min_length=1)
    """One changeset for each new node, and at least one."""

    warnings: tuple[str, ...] = ()
    """The warnings of the task, each a text for a person."""


class FractalBlock0x(FractalTrait):
    """The Fractal block: what the key ``fractal`` holds in the document of a
    0.x node. It is the Fractal trait, the provenance, the job mark and the kept
    mark."""

    role: Role0x
    """What the node is to Fractal. The list of 0.x roles is closed."""

    provenance: Provenance
    """The provenance of the node."""

    job_mark: JobMark
    """The job mark of the node."""

    kept: Kept | None = None
    """The kept mark of the node."""
