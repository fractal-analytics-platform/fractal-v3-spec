"""The changeset shapes of a 1.x dataset only.

A 1.x changeset has one type for every node, because 1.x lists every node in
the same way. The provenance trait is what the harness writes on a new 1.x
node, beside the Fractal trait.
"""

from typing import Annotated, Literal

from pydantic import Field

from fractal_spec.models.base import Model, OutputName
from fractal_spec.models.changeset.common import AddValue, JobMark, Provenance
from fractal_spec.models.node.common import FractalTrait, NodeHashBase, NodeRef, NodeType
from fractal_spec.models.node.v1x import FRACTAL_EXTENSION

FRACTAL_PROVENANCE = FRACTAL_EXTENSION + "provenance"
"""The type of the provenance trait on a 1.x node."""

FRACTAL_JOB_MARK = FRACTAL_EXTENSION + "job-mark"
"""The type of the job mark trait on a 1.x node."""


class CreatedNode1x(Model):
    """A node that a task wrote on a 1.x disk. The node has a document of its
    own."""

    type: NodeType
    """The type of the node."""

    id: str
    """The id of the node. The task creates the id."""

    name: str
    """The name of the node. The task writes the same name in the document of the
    node."""

    path: str
    """The folder where the task wrote the node, relative to the dataset."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait that the task provides for the node."""


class AddNode1x(Model):
    """A 1.x changeset: the task created one node of any type."""

    type: Literal["add_node"]
    """The type of the changeset of a node that has a folder."""

    output: OutputName | None = None
    """The name of the output of the node, in the task definition. It is empty for
    a node that no output declares."""

    node: CreatedNode1x
    """The new node."""

    parent: NodeRef
    """The collection that the new node goes inside."""


Changeset1x = Annotated[AddNode1x | AddValue, Field(discriminator="type")]
"""A changeset of a task on a 1.x dataset. The field ``type`` says which changeset
it is."""


class TaskOutput1x(Model):
    """The task output of a task on a 1.x dataset: the document that the task
    writes for the harness."""

    changesets: tuple[Changeset1x, ...]
    """One changeset for each new node. A probe and a job of a task with no exact output
    can have none."""

    warnings: tuple[str, ...] = ()
    """The warnings of the task, each a text for a user."""


class JobResult1x(TaskOutput1x):
    """The job result of a job on a 1.x dataset: the task output, with the job
    mark and the provenance. It holds no absolute folder."""

    job_mark: JobMark
    """The job mark that the harness wrote on each new node of the job."""

    provenance: Provenance
    """The provenance that the harness wrote on each new node of the job."""


class ProvenanceTrait1x(NodeHashBase):
    """The provenance trait of a 1.x node: the hash of the node with the output
    and the key, and the provenance."""

    type: Literal["https://fractal.example.org/v3/provenance"]
    """The type of the trait."""

    provenance: Provenance
    """The provenance of the node."""

    foreign: bool = False
    """True for a foreign node: the task did not write the data of the node."""


class JobMarkTrait1x(JobMark):
    """The job mark, as one trait of a 1.x node."""

    type: Literal["https://fractal.example.org/v3/job-mark"]
    """The type of the trait."""
