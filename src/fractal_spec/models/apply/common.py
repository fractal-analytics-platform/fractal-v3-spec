"""The apply shapes that every version shares."""

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import NodeRecord


class Refusal(Model):
    """A refusal: one changeset that the apply did not accept."""

    step: str
    """The id of the step of the job that returned the changeset."""

    primary: NodeRef
    """The primary node of the job that returned the changeset."""

    path: str
    """The folder of the new node that the changeset names, relative to the
    dataset."""

    reason: str
    """Why the apply refused the changeset."""


class ApplyResult(Model):
    """An apply result: what the apply returns to the server for one step."""

    records: tuple[NodeRecord, ...]
    """One node record for each new node that the apply listed."""

    refused: tuple[Refusal, ...]
    """The changesets that the apply refused. The apply listed none of them."""
