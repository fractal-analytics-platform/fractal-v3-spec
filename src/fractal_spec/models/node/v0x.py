"""The node shapes that are on a 0.5 disk only.

OME-Zarr 0.5 has no collection and no document for a dataset. The framework writes
one file of its own at the root, ``fractal_dataset.json``. These shapes describe
that file. The file follows the shape of a 1.x collection where 0.5 can.
"""

from typing import Literal

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeType, Path

Role0x = Literal["plate", "well", "image", "label", "table"]
"""The roles of a 0.5 node with a folder. The list is closed. The role of such a
node is also its type. A plate, a well and an image hold other nodes."""


class Entry0x(Model):
    """One node that a 0.5 dataset lists. A 0.5 node has no id."""

    type: NodeType
    """The type of the listed node."""

    name: str
    """The name of the listed node."""

    path: Path
    """Where the document of the listed node is."""


class Dataset0x(Model):
    """A 0.5 dataset, as a collection."""

    type: Literal["collection"]
    """A dataset is a collection."""

    name: str
    """The name of the dataset."""

    ome_zarr_version: Literal["0.5"]
    """The OME-Zarr version of every node in the dataset."""

    nodes: tuple[Entry0x, ...]
    """The nodes at the root of the dataset."""


class DatasetDocument0x(Model):
    """The document of a 0.5 dataset, ``fractal_dataset.json``. It is not
    OME-Zarr."""

    fractal: Dataset0x
    """The dataset."""
