"""The node shapes that every version and the server share."""

from typing import Literal

from pydantic import Field, JsonValue

from fractal_spec.models.base import Model

OmeZarrVersion = Literal["0.5", "1.0"]
"""An OME-Zarr version that a workflow can write. ``1.0`` is the name of 1.x."""

NodeType = str
"""``collection``, ``multiscale`` or the URI of a custom type. In 1.x, any type."""


class NodeRef(Model):
    """A node reference: where a node is."""

    path: str
    """The folder of the document that holds the node, relative to the dataset.
    The path of the dataset is ``.``."""

    id: str | None = None
    """The id of an inlined node in that document. It is empty for the node that
    the document is about, and always empty in 0.x."""


class ResolvedNodeRef(NodeRef):
    """A resolved node reference: a node reference with the folder of the
    dataset. A task receives one for each node argument."""

    dataset: str
    """The absolute folder of the dataset."""

    absolute_path: str
    """The absolute folder of the document that holds the node: the folder of
    the dataset and the path, joined."""


class FractalTrait(Model):
    """The Fractal trait: what Fractal states about a node."""

    role: str | None = None
    """What the node is to Fractal. In 0.x the role is one of a closed list. In
    1.x the role is free."""

    values: dict[str, JsonValue] = Field(default_factory=dict)
    """Free values of the node, for example the row of a well."""


class Kept(Model):
    """The kept mark of a node. A person writes it, and a run does not delete the
    node. A node without provenance is a kept node with no kept mark."""

    reason: str
    """Why the person keeps the node, in free text."""


class Path(Model):
    """A path: where the document of a listed node is."""

    type: Literal["zarr", "json"]
    """``zarr`` for a Zarr group, ``json`` for a JSON file."""

    format: Literal["relative"]
    """How to read ``href``. Only ``relative`` exists."""

    href: str
    """The location of the document, relative to the document that holds the
    path."""
