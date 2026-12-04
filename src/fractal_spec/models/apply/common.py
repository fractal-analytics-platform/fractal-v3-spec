"""The apply shapes that every version shares."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from fractal_spec.models.base import Model, OutputName
from fractal_spec.models.ledger.common import JobLine
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord
from fractal_spec.models.run.common import ScanResult
from fractal_spec.models.task.common import Job, PredictedNode, ProbeJob

RefusalReason = Literal[
    "not_exact",
    "path_exists",
    "foreign_absent",
    "foreign_hash",
    "no_parent",
    "not_valid",
]
"""Why the apply refuses a changeset. The list is closed, and ``docs/apply.md``
defines each word."""


class JobToApply(Model):
    """One job of an apply input: the job, and what the apply compares its
    changesets with."""

    job: Job | ProbeJob
    """The job, or the job of a probe, as the engine created it."""

    outputs: dict[OutputName, PredictedNode] = Field(default_factory=dict)
    """The node of each exact output, by the name of the output, as the
    prediction states it."""

    foreign: tuple[OutputName, ...] = ()
    """The names of the outputs that have the mark ``foreign``."""


class ApplyInput(Model):
    """An apply input: what the apply receives for one set of jobs."""

    dataset: DatasetRecord
    """The dataset record of the dataset."""

    jobs: tuple[JobToApply, ...]
    """The jobs of the set."""


class Refusal(Model):
    """A refusal: one changeset that the apply did not accept."""

    job: UUID
    """The id of the job that returned the changeset."""

    node: NodeRef
    """The new node that the changeset names. For an exact output with no
    changeset, the predicted node."""

    reason: RefusalReason
    """Why the apply refused the changeset."""

    text: str
    """The reason as a text for a user."""


class ApplyResult(Model):
    """An apply result: what one apply returns to the server."""

    records: tuple[NodeRecord, ...]
    """One node record for each node of each applied job, and for each new or
    changed node of a probe."""

    jobs: tuple[JobLine, ...] = ()
    """The job line of each applied job, as the apply wrote it in the ledger."""

    refused: tuple[Refusal, ...]
    """The changesets that the apply refused. A job with a refusal is not
    applied."""

    scans: tuple[ScanResult, ...] = ()
    """One scan result for each applied probe."""
