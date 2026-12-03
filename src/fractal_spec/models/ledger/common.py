"""The ledger shapes that every version shares."""

from typing import Annotated, Literal

from pydantic import Field, RootModel, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import AnyProvenance, JobMark
from fractal_spec.models.node.common import Hash, NodeRecordBase, NodeRef, NodeState

EntryState = NodeState | Literal["gone"]
"""The state of a ledger entry: the state of the node, or ``gone`` when the node is
deleted."""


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


class NodeLine(NodeRecordBase):
    """A node line of the ledger: the start of the entry of one node. It holds
    what the node record holds, except the provenance and the job mark."""

    line: Literal["node"]
    """The kind of the line."""

    state: NodeState
    """The state of the entry at this line. An entry starts with a node that
    exists, so the state is not ``gone``."""

    job: Hash
    """The hash of the job that created the node. The job line with this hash
    holds the provenance and the job mark."""

    parent: NodeRef
    """The node that holds the node."""

    @model_validator(mode="after")
    def _only_an_auxiliary_node_has_a_value(self) -> "NodeLine":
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

    state: EntryState
    """The new state of the entry."""


class LedgerLine(RootModel[Annotated[JobLine | NodeLine | StateLine, Field(discriminator="line")]]):
    """A ledger line: one line of the file ``fractal/ledger.jsonl`` of a dataset.
    The field ``line`` says which of the three kinds the line is."""
