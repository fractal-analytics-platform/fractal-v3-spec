"""The node shapes that every version and the server share."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue

from fractal_spec.models.base import Model

OmeZarrVersion = Literal["0.5", "1.0"]
"""An OME-Zarr version that a workflow can write. ``1.0`` is the name of 1.x."""

NodeType = str
"""``collection``, ``multiscale`` or the URI of a custom type. In 1.x, any type."""

Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
"""A hash: the SHA-256 of the canonical form of a JSON document, as 64 hex
characters in lower case."""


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

    dataset: str
    """The absolute folder of the dataset."""

    absolute_path: str
    """The absolute folder of the document that holds the node: the folder of
    the dataset and the path, joined."""

    value: dict[str, JsonValue] | None = None
    """The value of an auxiliary node. It is empty for every other node."""


class FractalTrait(Model):
    """The Fractal trait: what the framework states about a node."""

    role: str | None = None
    """What the node is for the framework. In 0.5 the role is one of a closed
    list. In 1.x the role is free."""

    values: dict[str, JsonValue] = Field(default_factory=dict)
    """Free values of the node, for example the row of a well."""


class Path(Model):
    """A path: where the document of a listed node is."""

    type: Literal["zarr", "json"]
    """``zarr`` for a Zarr group, ``json`` for a JSON file."""

    format: Literal["relative"]
    """How to read ``href``. Only ``relative`` exists."""

    href: str
    """The location of the document, relative to the document that holds the
    path."""
