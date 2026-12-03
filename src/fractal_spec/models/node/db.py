"""The node shapes that the server stores. No disk holds them.

The records have the same shape for every OME-Zarr version.
"""

from typing import Literal

from pydantic import JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import AnyProvenance, JobMark
from fractal_spec.models.node.common import FractalTrait, Hash, NodeRef, NodeType, OmeZarrVersion


class DatasetRecord(Model):
    """A dataset record: what the server knows about one dataset."""

    name: str
    """The name of the dataset. It is unique in a database."""

    folder: str
    """The absolute folder of the dataset. No other record holds an absolute
    folder."""

    ome_zarr_version: OmeZarrVersion
    """The OME-Zarr version of every node in the dataset."""


class NodeRecord(NodeRef):
    """A node record: what the server knows about one node."""

    type: NodeType
    """The type of the node."""

    name: str
    """The name of the node."""

    parent: NodeRef | None = None
    """The node that holds the node. It is empty for the dataset."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait of the node."""

    hash: Hash
    """The hash of the node."""

    output: str | None = None
    """The name of the output of the node, in the task definition. It is empty for
    the dataset, and for a node that no output declares."""

    key: str | None = None
    """The path of the node, when the output declares no path."""

    value: dict[str, JsonValue] | None = None
    """The value of an auxiliary node. It is empty for every other node."""

    provenance: AnyProvenance | None = None
    """The provenance of the node. It is empty for the dataset only."""

    job_mark: JobMark | None = None
    """The job mark of the node. It is empty for the dataset only."""

    foreign: bool = False
    """True for a foreign node: the task did not write the data of the node."""

    state: Literal["data", "no_data"] = "data"
    """``data``: the node has its data. ``no_data``: the clear removed the data,
    and only the ledger holds the node."""

    @model_validator(mode="after")
    def _only_the_dataset_has_no_provenance(self) -> "NodeRecord":
        is_dataset = self.path == "." and self.id is None
        made = (self.provenance, self.job_mark)
        named = (self.output, self.key, self.value)
        if is_dataset and any(part is not None for part in made + named):
            raise ValueError("the dataset has no output, no provenance and no job mark")
        if is_dataset and (self.state != "data" or self.foreign):
            raise ValueError("the dataset always has its data, and it is not foreign")
        if self.type == "auxiliary" and (self.state != "data" or self.foreign):
            raise ValueError("an auxiliary node always has the state data, and it is not foreign")
        if not is_dataset and any(part is None for part in made):
            raise ValueError(
                "a node record needs a provenance and a job mark: a node enters through a job"
            )
        return self
