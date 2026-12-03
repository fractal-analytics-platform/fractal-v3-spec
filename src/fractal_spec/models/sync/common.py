"""The sync shapes that every version shares."""

from fractal_spec.models.base import Model, ScanId
from fractal_spec.models.ledger.common import JobLine
from fractal_spec.models.node.common import Hash, NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord


class SyncInput(Model):
    """A sync input: what the sync receives."""

    dataset: DatasetRecord
    """The dataset record of the dataset."""


class ScanList(Model):
    """The list of one scan and its last probe, as the sync reads them in the
    ledger."""

    scan: ScanId
    """The id of the scan."""

    probe: JobLine
    """The job line of the last probe of the scan."""

    nodes: tuple[Hash, ...]
    """The hash of each node of the list of the scan."""


class SyncResult(Model):
    """A sync result: what one sync returns to the server."""

    records: tuple[NodeRecord, ...]
    """One node record for each node that the dataset holds, the dataset
    included."""

    jobs: tuple[JobLine, ...] = ()
    """The job line of each applied job. A probe is not in this list."""

    scans: tuple[ScanList, ...] = ()
    """The list and the last probe of each scan that the ledger names."""

    missing: tuple[NodeRef, ...] = ()
    """The nodes that a list names and that have no document on disk."""

    unlisted: tuple[str, ...] = ()
    """The folders, relative to the dataset, that hold a document that no list
    names."""
