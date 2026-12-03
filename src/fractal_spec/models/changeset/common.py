"""The changeset shapes that every version shares."""

import json
from typing import Literal
from uuid import UUID

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import FractalTrait, Hash, NodeRef
from fractal_spec.models.task.common import TaskRef

VALUE_LIMIT = 16 * 1024
"""The largest value of an auxiliary node, in bytes of its canonical form."""


class AddValue(Model):
    """The changeset of an auxiliary node: the task created a small JSON value,
    and no folder. It is the same in every OME-Zarr version."""

    type: Literal["add_value"]
    """The type of the changeset."""

    output: str
    """The name of the output of the node, in the task definition."""

    key: str
    """The key of the node. It is unique in one job among the nodes of one output,
    and it is the name of the node."""

    inside: NodeRef
    """The node that the new node goes inside."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait that the task provides for the node, with its role."""

    value: dict[str, JsonValue]
    """The value of the node, a JSON object."""

    @model_validator(mode="after")
    def _a_value_is_small(self):
        text = json.dumps(self.value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        if len(text.encode()) > VALUE_LIMIT:
            raise ValueError(f"the value of an auxiliary node has at most {VALUE_LIMIT} bytes")
        return self


class PrimaryHash(Model):
    """The node of the primary node argument, in a provenance."""

    name: str
    """The name of the primary node argument."""

    node: Hash
    """The hash of the node."""


class Provenance(Model):
    """The provenance of a node: the task that created the node, with its
    parameters and the hashes of its inputs. Every new node of a job has the same
    provenance."""

    scheme: Literal[1]
    """The version of the rules of the hash."""

    task: TaskRef
    """The task that created the node."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the job."""

    primary: PrimaryHash
    """The node of the primary node argument of the job."""

    secondary: dict[str, Hash | tuple[Hash, ...] | None] = Field(default_factory=dict)
    """The hash, or the list of hashes, of the node of each secondary node
    argument of the job, by name. A list has the order of the task input."""


class ProbeProvenance(Model):
    """The provenance of a probe: the scan, with its scan task and the values of
    its parameters. Every node that the probe returns has this provenance."""

    scheme: Literal[1]
    """The version of the rules of the hash."""

    scan: str
    """The id of the scan in the workflow."""

    task: TaskRef
    """The scan task of the probe."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the probe."""


AnyProvenance = Provenance | ProbeProvenance
"""The provenance of a node: of a job, or of a probe for a node of a scan."""


class JobMark(Model):
    """The job mark of a node: the id of the run and the id of the job that created
    the node. The framework compares the two ids with nothing."""

    run: UUID
    """The id of the run. For a node of a probe, the id of the scan request."""

    job: UUID
    """The id of the job."""
