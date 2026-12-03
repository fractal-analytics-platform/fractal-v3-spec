"""The changeset shapes of a 1.x dataset only.

A 1.x changeset has one type for every node, because 1.x lists every node in
the same way. The provenance trait is what the harness writes on a new 1.x
node, beside the Fractal trait.
"""

from typing import Literal

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import AddValue, AnyProvenance, JobMark
from fractal_spec.models.node.common import FractalTrait, Hash, NodeRef, NodeType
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

    name: str | None = None
    """The name of the node."""

    path: str
    """The folder where the task wrote the node, relative to the dataset."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait that the task provides for the node."""


class Changeset1x(Model):
    """A 1.x changeset: the task created one node of any type."""

    type: Literal["add_node"]
    """The type of the changeset of a node that has a folder."""

    output: str | None = None
    """The name of the output of the node, in the task definition. It is empty for
    a node that no output declares."""

    node: CreatedNode1x
    """The new node."""

    inside: NodeRef
    """The collection that the new node goes inside."""


class TaskOutput1x(Model):
    """The task output of a task on a 1.x dataset: the document that the task
    writes for the harness."""

    changesets: tuple[Changeset1x | AddValue, ...]
    """One changeset for each new node. A probe and a job of a task with no exact output
    can have none."""

    warnings: tuple[str, ...] = ()
    """The warnings of the task, each a text for a user."""


class JobResult1x(Model):
    """The job result of a job on a 1.x dataset: the job mark, the provenance
    and the changesets. It holds no absolute folder."""

    job_mark: JobMark
    """The job mark that the harness wrote on each new node of the job."""

    provenance: AnyProvenance
    """The provenance that the harness wrote on each new node of the job."""

    changesets: tuple[Changeset1x | AddValue, ...]
    """One changeset for each new node. A probe and a job of a task with no exact output
    can have none."""

    warnings: tuple[str, ...] = ()
    """The warnings of the task, each a text for a user."""


class ProvenanceTrait1x(Model):
    """The provenance trait of a 1.x node: the hash of the node with the output
    and the key, and the provenance."""

    type: Literal["https://fractal.example.org/v3/provenance"]
    """The type of the trait."""

    hash: Hash
    """The hash of the node."""

    output: str | None = None
    """The name of the output of the node, in the task definition. It is empty for
    a node that no output declares."""

    key: str | None = None
    """The path of the node, when the output declares no path."""

    provenance: AnyProvenance
    """The provenance of the node."""


class JobMarkTrait1x(JobMark):
    """The job mark, as one trait of a 1.x node."""

    type: Literal["https://fractal.example.org/v3/job-mark"]
    """The type of the trait."""
