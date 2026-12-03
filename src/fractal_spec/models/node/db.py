"""The node shapes that the server stores. No disk holds them.

The records have the same shape for every OME-Zarr version.
"""

from pydantic import model_validator

from fractal_spec.models.base import AbsoluteFolder, DatasetName, Model
from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.node.common import NodeRecordBase, NodeRef, NodeState, OmeZarrVersion


class DatasetRecord(Model):
    """A dataset record: what the server knows about one dataset."""

    name: DatasetName
    """The name of the dataset. It is unique in a database."""

    folder: AbsoluteFolder
    """The absolute folder of the dataset. No other record holds an absolute
    folder."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version of every node in the dataset."""


class NodeRecord(NodeRecordBase):
    """A node record: what the server knows about one node."""

    parent: NodeRef | None = None
    """The node that holds the node. It is empty for the dataset."""

    provenance: Provenance | None = None
    """The provenance of the node. It is empty for the dataset only."""

    job_mark: JobMark | None = None
    """The job mark of the node. It is empty for the dataset only."""

    state: NodeState = "data"
    """``data``: the node has its data. ``no_data``: the clear removed the data,
    and only the ledger holds the node."""

    @model_validator(mode="after")
    def _only_the_dataset_has_no_provenance(self) -> "NodeRecord":
        is_dataset = self.path == "." and self.id is None
        made = (self.provenance, self.job_mark)
        named = (self.output, self.key, self.value)
        if is_dataset and any(part is not None for part in made + named):
            raise ValueError("the dataset has no output, no provenance and no job mark")
        if is_dataset and (self.state != "data" or self.foreign):
            raise ValueError("the dataset always has its data, and it is not foreign")
        auxiliary = self.type == "auxiliary"
        if auxiliary != (self.value is not None):
            raise ValueError("an auxiliary node has a value, and no other node has one")
        if auxiliary and (self.state != "data" or self.foreign):
            raise ValueError("an auxiliary node always has the state data, and it is not foreign")
        if not is_dataset and any(part is None for part in made):
            raise ValueError(
                "a node record needs a provenance and a job mark: a node enters through a job"
            )
        return self
