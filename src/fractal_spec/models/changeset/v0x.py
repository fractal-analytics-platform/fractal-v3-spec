"""The changeset shapes of a 0.5 dataset only.

A 0.5 changeset has one type for each role, because 0.5 lists each role in its
own way. The Fractal block is what the harness writes on a new 0.5 node.
"""

from typing import Annotated, Literal

from pydantic import Field

from fractal_spec.models.base import Model, OutputName
from fractal_spec.models.changeset.common import AddValue, JobMark, Provenance
from fractal_spec.models.node.common import FractalTrait, NodeHashBase, NodeRef, Values
from fractal_spec.models.node.v0x import Role0x


class AddNode0x(Model):
    """A 0.5 changeset: the task created one node with a 0.5 role."""

    type: Literal["add_plate", "add_well", "add_image", "add_label", "add_table"]
    """What the new node is. The role is the type without ``add_``."""

    output: OutputName | None = None
    """The name of the output of the node, in the task definition. It is empty for
    a node that no output declares."""

    name: str
    """The name of the new node."""

    path: str
    """The folder where the task wrote the new node, relative to the dataset."""

    parent: NodeRef
    """The node that the new node goes inside, for example the dataset for a
    plate, the plate for a well, the image for a label."""

    values: Values = Field(default_factory=dict)
    """The free values that the task provides for the Fractal trait of the node,
    for example the row of a well."""


Changeset0x = Annotated[AddNode0x | AddValue, Field(discriminator="type")]
"""A changeset of a task on a 0.5 dataset. The field ``type`` says which changeset
it is."""


class TaskOutput0x(Model):
    """The task output of a task on a 0.5 dataset: the document that the task
    writes for the harness."""

    changesets: tuple[Changeset0x, ...]
    """One changeset for each new node. A probe and a job of a task with no exact output
    can have none."""

    warnings: tuple[str, ...] = ()
    """The warnings of the task, each a text for a user."""


class JobResult0x(TaskOutput0x):
    """The job result of a job on a 0.5 dataset: the task output, with the job
    mark and the provenance. It holds no absolute folder."""

    job_mark: JobMark
    """The job mark that the harness wrote on each new node of the job."""

    provenance: Provenance
    """The provenance that the harness wrote on each new node of the job."""


class FractalBlock0x(NodeHashBase, FractalTrait):
    """The Fractal block: what the key ``fractal`` holds in the document of a
    0.5 node. It is the Fractal trait, the hash with the output and the key, the
    provenance and the job mark."""

    role: Role0x
    """What the node is for the framework. The list of 0.5 roles is closed."""

    provenance: Provenance
    """The provenance of the node."""

    job_mark: JobMark
    """The job mark of the node."""

    foreign: bool = False
    """True for a foreign node: the task did not write the data of the node."""
