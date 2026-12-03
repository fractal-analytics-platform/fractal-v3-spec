"""The delete shapes that every version shares."""

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import Hash, NodeRef
from fractal_spec.models.node.db import DatasetRecord


class DeleteInput(Model):
    """A delete input: what the delete receives."""

    dataset: DatasetRecord
    """The dataset record of the dataset."""

    nodes: tuple[NodeRef, ...]
    """The nodes to delete. A node reference can also name a missing node or a
    folder of unlisted data."""


class DeleteResult(Model):
    """A delete result: what one delete returns to the server."""

    removed: tuple[NodeRef, ...]
    """The nodes that no longer exist after the delete: the nodes to delete, and
    each node inside them."""

    job_hashes: tuple[Hash, ...] = ()
    """The hash of each job that is no longer applied, because the delete removed
    one of its nodes or, for a job with no node, a node that its provenance
    names."""
