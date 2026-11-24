"""The node shapes that the server keeps. No disk holds them.

The records have the same shape for every OME-Zarr version.
"""

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import Provenance
from fractal_spec.models.node.common import FractalTrait, Kept, NodeRef, NodeType, OmeZarrVersion


class DatasetRecord(Model):
    """A dataset record: what the server knows about one dataset."""

    name: str
    """The name of the dataset."""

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
    """The provenance of the node. It is empty for a node that no job made."""

    kept: Kept | None = None
    """The kept mark of the node."""
