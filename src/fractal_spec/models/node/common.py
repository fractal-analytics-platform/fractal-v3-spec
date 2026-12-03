"""The node shapes that every version and the server share."""

from typing import Annotated, Literal, TypeVar

from pydantic import Field, JsonValue

from fractal_spec.models.base import AbsoluteFolder, Model, OutputName

OmeZarrVersion = Literal["0.5", "1.0"]
"""An OME-Zarr version that a workflow can write. ``1.0`` is the name of 1.x."""

NodeType = str
"""``collection``, ``multiscale`` or the URI of a custom type. In 1.x, any type.
In 0.5, the role of the node. An auxiliary node has the type ``auxiliary``."""

Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
"""A hash: the SHA-256 of the canonical form of a JSON document, as 64 hex
characters in lower case."""

NodeState = Literal["data", "no_data"]
"""The state of a node that exists. ``data``: the node has its data. ``no_data``:
the clear removed the data, and only the ledger holds the node."""

Value = dict[str, JsonValue]
"""The value of an auxiliary node, a JSON object."""

Values = dict[str, JsonValue]
"""The free values of a Fractal trait, by key."""

X = TypeVar("X")

Bound = X | tuple[X, ...] | None
"""What a job binds to one secondary node argument: one node, a list of nodes, or
nothing. ``X`` is the form of a node, for example a hash or a node reference."""


class NodeRef(Model):
    """A node reference: where a node is."""

    path: str
    """The folder of the document that holds the node, relative to the dataset.
    The path of the dataset is ``.``."""

    id: str | None = None
    """The id of an inlined node in that document. It is empty for the node that
    the document is about. For an auxiliary node, ``path`` is the folder of its
    parent and the id is ``<output>/<key>``. In 0.5 only an auxiliary node has an
    id."""


class ResolvedNodeRef(NodeRef):
    """A resolved node reference: a node reference with the folder of the
    dataset. A task receives one for each node argument."""

    dataset_folder: AbsoluteFolder
    """The absolute folder of the dataset."""

    absolute_path: AbsoluteFolder
    """The absolute folder of the document that holds the node: the folder of
    the dataset and the path, joined."""

    value: Value | None = None
    """The value of an auxiliary node. It is empty for every other node."""


class NodeHashBase(Model):
    """The hash of a node, with the output and the key that the hash comes from."""

    hash: Hash
    """The hash of the node."""

    output: OutputName | None = None
    """The name of the output of the node, in the task definition. It is empty for
    a node that no output declares."""

    key: str | None = None
    """The path of the node, when the output declares no path. For an auxiliary
    node, the key of its changeset."""


class FractalTrait(Model):
    """The Fractal trait: what the framework states about a node."""

    role: str | None = None
    """What the node is for the framework. In 0.5 the role is one of a closed
    list. In 1.x the role is free."""

    values: Values = Field(default_factory=dict)
    """Free values of the node, for example the row of a well."""


class NodeRecordBase(NodeHashBase, NodeRef):
    """What a node record and a node line share: what the framework knows about
    one node, without the job that created the node."""

    type: NodeType
    """The type of the node."""

    name: str
    """The name of the node."""

    fractal: FractalTrait = FractalTrait()
    """The Fractal trait of the node."""

    value: Value | None = None
    """The value of an auxiliary node. It is empty for every other node."""

    foreign: bool = False
    """True for a foreign node: the task did not write the data of the node."""


class Path(Model):
    """A path: where the document of a listed node is."""

    type: Literal["zarr", "json"]
    """``zarr`` for a Zarr group, ``json`` for a JSON file."""

    format: Literal["relative"]
    """How to read ``href``. Only ``relative`` exists."""

    href: str
    """The location of the document, relative to the document that holds the
    path."""
