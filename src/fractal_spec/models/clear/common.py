"""The clear shapes that every version shares."""

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord


class ClearInput(Model):
    """A clear input: what the clear receives."""

    dataset: DatasetRecord
    """The dataset record of the dataset."""

    nodes: tuple[NodeRef, ...]
    """The nodes whose data the clear removes."""


class ClearResult(Model):
    """A clear result: what one clear returns to the server."""

    cleared: tuple[NodeRef, ...]
    """The nodes that have no data after the clear, with each node inside them
    that has the state ``no_data``."""
