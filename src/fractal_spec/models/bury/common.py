"""The bury shapes that every version shares."""

from fractal_spec.models.base import Model
from fractal_spec.models.delete.common import KeptNode
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import NodeRecord


class Graveyard(Model):
    """The graveyard: the file ``fractal/graveyard.json`` of a dataset. It holds
    the node record of each buried node."""

    records: tuple[NodeRecord, ...] = ()
    """The node records of the buried nodes."""


class BuryResult(Model):
    """A bury result: what one bury gives to the server."""

    buried: tuple[NodeRef, ...]
    """The nodes of the list that are buried after the bury."""

    kept: tuple[KeptNode, ...]
    """The kept nodes that the bury found. When the bury finds one, it buries
    no node."""
