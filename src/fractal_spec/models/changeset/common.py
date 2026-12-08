"""The changeset shapes that every version shares."""

import json
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from fractal_spec.models.base import Model, OutputName, ScanId
from fractal_spec.models.node.common import Bound, FractalTrait, Hash, NodeRef, Value
from fractal_spec.models.task.common import Parameters, TaskRef

VALUE_LIMIT = 16 * 1024
"""The largest value of an auxiliary node, in bytes of its canonical form."""


class AddValue(Model):
    """The changeset of an auxiliary node: the task created a small JSON value,
    and no folder. It is the same in every OME-Zarr version."""

    type: Literal["add_value"]
    """The type of the changeset."""

    output: OutputName
    """The name of the output of the node, in the task definition."""

    key: str
    """The key of the node. It is unique among the nodes of one output with the
    same parent, and it is the name of the node."""

    parent: NodeRef
    """The node that the new node goes inside."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait that the task provides for the node, with its role."""

    value: Value
    """The value of the node, a JSON object."""

    @model_validator(mode="after")
    def _a_value_is_small(self):
        text = json.dumps(self.value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        if len(text.encode()) > VALUE_LIMIT:
            raise ValueError(f"the value of an auxiliary node has at most {VALUE_LIMIT} bytes")
        return self


class ProvenanceNode(Model):
    """A node of a job, in a provenance: the hash of the node, with the node
    reference that the job held."""

    node: Hash
    """The hash of the node."""

    path: str | None = None
    """The path of the node reference of the node, when the job ran. A person
    reads it, and the hash of the job does not hold it."""

    id: str | None = None
    """The id of the node reference of the node, when the job ran. It is empty
    for a node that is not an auxiliary node. The hash of the job does not hold
    it."""


class PrimaryHash(ProvenanceNode):
    """The node of the primary node argument, in a provenance."""

    name: str
    """The name of the primary node argument."""


class ProvenanceBase(Model):
    """What the provenance of a job and the provenance of a probe share."""

    scheme: Literal[1]
    """The version of the rules of the hash."""

    task: TaskRef
    """The task that created the node. For a probe, the scan task."""

    parameters: Parameters
    """The values of the parameters of the job, or of the probe."""


class JobProvenance(ProvenanceBase):
    """The provenance of a node: the task that created the node, with its
    parameters and the nodes of the job. Every new node of a job has the same
    provenance."""

    primary: PrimaryHash
    """The node of the primary node argument of the job."""

    secondary: dict[str, Bound[ProvenanceNode]] = Field(default_factory=dict)
    """The node, or the list of nodes, of each secondary node argument of the
    job, by name. A list has the order of the task input."""


class ProbeProvenance(ProvenanceBase):
    """The provenance of a probe: the scan, with its scan task and the values of
    its parameters. Every node that the probe returns has this provenance."""

    scan: ScanId
    """The id of the scan in the workflow."""


Provenance = JobProvenance | ProbeProvenance
"""The provenance of a node: of a job, or of a probe for a node of a scan."""


class JobMark(Model):
    """The job mark of a node: the id of the run and the id of the job that created
    the node. The framework compares the two ids with nothing."""

    run: UUID
    """The id of the run. For a node of a probe, the id of the scan request."""

    job: UUID
    """The id of the job."""
