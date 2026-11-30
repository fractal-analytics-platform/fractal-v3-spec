"""The delete shapes that every version shares."""

from pydantic import model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import Kept, NodeRef


class KeptNode(Model):
    """A kept node that the delete found on disk, with its kept mark."""

    node: NodeRef
    """The kept node."""

    kept: Kept
    """The kept mark in the document of the node."""


class DeleteResult(Model):
    """A delete result: what one delete gives to the server."""

    removed: tuple[NodeRef, ...]
    """The nodes that the delete removed."""

    kept: tuple[KeptNode, ...]
    """The kept nodes that the delete found. When the delete finds one, it
    removes no node."""

    @model_validator(mode="after")
    def _a_kept_node_stops_the_delete(self) -> "DeleteResult":
        if self.kept and self.removed:
            raise ValueError("a delete that finds a kept node removes no node")
        return self
