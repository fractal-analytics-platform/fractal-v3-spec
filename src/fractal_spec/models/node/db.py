"""The node shapes that the server stores. No disk holds them.

The records have the same shape for every OME-Zarr version.
"""

from pydantic import model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.node.common import FractalTrait, Kept, NodeRef, NodeType, OmeZarrVersion


class DatasetRecord(Model):
    """A dataset record: what the server knows about one dataset."""

    name: str
    """The name of the dataset. It is unique in a database."""

    folder: str
    """The absolute folder of the dataset. No other record holds an absolute
    folder."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version of every node in the dataset."""


class NodeRecord(NodeRef):
    """A node record: what the server knows about one node."""

    type: NodeType
    """The type of the node."""

    name: str
    """The name of the node."""

    parent: NodeRef | None = None
    """The node that holds the node. It is empty for the dataset."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait of the node."""

    provenance: Provenance | None = None
    """The provenance of the node. It is empty for the dataset only."""

    job_mark: JobMark | None = None
    """The job mark of the node. It is empty for the dataset only."""

    kept: Kept | None = None
    """The kept mark of the node."""

    buried: bool = False
    """True for a buried node: the node has no data on disk, and the graveyard
    holds this node record."""

    @model_validator(mode="after")
    def _only_the_dataset_has_no_provenance(self) -> "NodeRecord":
        is_dataset = self.path == "." and self.id is None
        if is_dataset and (self.provenance is not None or self.job_mark is not None):
            raise ValueError("the dataset has no provenance and no job mark")
        if self.buried and (is_dataset or self.kept is not None):
            raise ValueError("the dataset and a kept node are never buried")
        if not is_dataset and (self.provenance is None or self.job_mark is None):
            raise ValueError(
                "a node record needs a provenance and a job mark: a node enters through a job"
            )
        return self
