"""The ledger shapes that every version shares."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue, RootModel, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import AnyProvenance, JobMark
from fractal_spec.models.node.common import FractalTrait, Hash, NodeRef, NodeType

State = Literal["data", "no_data", "gone"]
"""The state of a ledger entry. ``data``: the node has its record and its data.
``no_data``: the node has its record, and the clear removed its data. ``gone``: the node
is deleted."""


class JobLine(Model):
    """A job line of the ledger: one job or one probe that was applied, with its
    provenance and its nodes."""

    line: Literal["job"]
    """The kind of the line."""

    hash: Hash
    """The hash of the job."""

    job_mark: JobMark
    """The id of the run and the id of the job."""

    provenance: AnyProvenance
    """The provenance of the job. Every node of the job has this provenance."""

    nodes: tuple[Hash, ...]
    """The hashes of the nodes that the job created, or that the probe returned."""


class NodeLine(NodeRef):
    """A node line of the ledger: the start of the entry of one node. It holds
    what the node record holds, except the provenance and the job mark."""

    line: Literal["node"]
    """The kind of the line."""

    hash: Hash
    """The hash of the node."""

    state: State
    """The state of the entry at this line."""

    job: Hash
    """The hash of the job that created the node. The job line with this hash
    holds the provenance and the job mark."""

    output: str | None = None
    """The name of the output of the node, in the task definition. It is empty for
    a node that no output declares."""

    key: str | None = None
    """The path of the node, when the output declares no path."""

    type: NodeType
    """The type of the node."""

    name: str
    """The name of the node."""

    parent: NodeRef
    """The node that holds the node."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait of the node."""

    foreign: bool = False
    """True for a foreign node: the task did not write the data of the node."""

    value: dict[str, JsonValue] | None = None
    """The value of an auxiliary node. It is empty for every other node."""

    @model_validator(mode="after")
    def _an_entry_starts_with_a_node(self) -> "NodeLine":
        if self.state == "gone":
            raise ValueError("a node line does not have the state gone: an entry starts with it")
        auxiliary = self.type == "auxiliary"
        if auxiliary != (self.value is not None):
            raise ValueError("an auxiliary node has a value, and no other node has one")
        if auxiliary and (self.state != "data" or self.foreign):
            raise ValueError("an auxiliary node always has the state data, and it is not foreign")
        return self


class StateLine(Model):
    """A state line of the ledger: the entry of one node has a new state."""

    line: Literal["state"]
    """The kind of the line."""

    hash: Hash
    """The hash of the node."""

    state: State
    """The new state of the entry."""


class LedgerLine(RootModel[Annotated[JobLine | NodeLine | StateLine, Field(discriminator="line")]]):
    """A ledger line: one line of the file ``fractal/ledger.jsonl`` of a dataset.
    The field ``line`` says which of the three kinds the line is."""
