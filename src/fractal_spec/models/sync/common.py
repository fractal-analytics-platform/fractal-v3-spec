"""The sync shapes that every version shares."""

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import NodeRecord


class SyncResult(Model):
    """A sync result: what one sync returns to the server."""

    records: tuple[NodeRecord, ...]
    """One node record for each node that the disk holds, the dataset
    included."""

    missing: tuple[NodeRef, ...] = ()
    """The nodes that a list names and that have no document on disk."""

    unlisted: tuple[str, ...] = ()
    """The folders, relative to the dataset, that hold a document that no list
    names."""
