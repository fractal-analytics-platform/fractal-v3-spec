"""The delete shapes that every version shares."""

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import Kept, NodeRef


class KeptNode(Model):
    """A kept node that the delete found on disk, with its kept mark."""

    node: NodeRef
    """The kept node."""

    kept: Kept
    """The kept mark in the document of the node."""


class DeleteResult(Model):
    """A delete result: what one delete returns to the server."""

    removed: tuple[NodeRef, ...]
    """The nodes to delete that no longer exist after the delete."""

    kept: tuple[KeptNode, ...]
    """The kept nodes that the delete found. When the delete finds one, it
    removes no node. Then ``removed`` names only the nodes that an earlier
    delete removed."""
