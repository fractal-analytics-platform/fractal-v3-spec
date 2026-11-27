"""The node shapes that are on a 1.x disk only.

OME-Zarr 1.x has collections. The shapes follow the revision of RFC-8. A 1.x
dataset is a collection, and Fractal adds no file.
"""

from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import FractalTrait, Kept, NodeType, Path

FRACTAL_EXTENSION = "https://fractal.design/v3/"
"""The id of the Fractal extension. The id starts the name of each custom type
of Fractal."""

FRACTAL_TRAIT = FRACTAL_EXTENSION + "trait"
"""The type of the Fractal trait on a 1.x node."""


class Trait1x(Model):
    """A trait: one statement of what a node is for. The type of the trait
    defines the other fields of the trait."""

    model_config = ConfigDict(extra="allow")

    type: str
    """The type of the trait, for example ``plate`` or ``well``."""


class FractalTrait1x(FractalTrait):
    """The Fractal trait, as one trait of a 1.x node."""

    type: Literal["https://fractal.design/v3/trait"]
    """The type of the trait."""


class KeptTrait1x(Kept):
    """The kept mark, as one trait of a 1.x node."""

    type: Literal["https://fractal.design/v3/kept"]
    """The type of the trait."""


class ExtensionSchema1x(Model):
    """A schema of the custom types of an extension."""

    type: Literal["jsonschema", "linkml"]
    """The language of the schema."""

    url: str
    """Where the schema is."""


class Extension1x(Model):
    """An extension that a document uses."""

    id: str
    """The id of the extension, a URI."""

    version: str
    """The version of the extension."""

    name: str | None = None
    """The name of the extension, for a person to read."""

    schemas: tuple[ExtensionSchema1x, ...] = Field(min_length=1)
    """The schemas of the custom types of the extension."""


FRACTAL_EXTENSION_1X = Extension1x(
    id=FRACTAL_EXTENSION,
    version="1.0",
    name="Fractal",
    schemas=(
        ExtensionSchema1x(
            type="jsonschema", url=FRACTAL_EXTENSION + "fractal-trait-1x.schema.json"
        ),
        ExtensionSchema1x(
            type="jsonschema", url=FRACTAL_EXTENSION + "provenance-trait-1x.schema.json"
        ),
        ExtensionSchema1x(
            type="jsonschema", url=FRACTAL_EXTENSION + "job-mark-trait-1x.schema.json"
        ),
        ExtensionSchema1x(type="jsonschema", url=FRACTAL_EXTENSION + "kept-trait-1x.schema.json"),
    ),
)
"""The Fractal extension, as a 1.x document names it. The version is the version
of the four schemas, and not the version of Fractal."""


class Entry1x(Model):
    """One node that a 1.x collection lists."""

    type: NodeType
    """The type of the listed node."""

    id: str
    """The id of the listed node."""

    name: str | None = None
    """The name of the listed node, for a person to read."""

    path: Path
    """Where the document of the listed node is."""

    traits: tuple[Trait1x, ...] = ()
    """The traits of the listed node in this collection."""


class Collection1x(Model):
    """A 1.x collection."""

    version: Literal["1.0"]
    """The OME-Zarr version of the document."""

    type: Literal["collection"]
    """The type of the node."""

    id: str
    """The id of the collection."""

    name: str | None = None
    """The name of the collection, for a person to read."""

    extensionManifest: tuple[Extension1x, ...] = ()
    """The extensions that the document uses."""

    traits: tuple[Trait1x, ...] = ()
    """The traits of the collection."""

    nodes: tuple[Entry1x, ...]
    """The nodes that the collection lists."""


class CollectionDocument1x(Model):
    """A document that holds a 1.x collection under the key ``ome``. A 1.x
    dataset is one."""

    ome: Collection1x
    """The collection."""


class Node1x(Model):
    """A 1.x node that is not a collection, for example a multiscale. The
    metadata of its type, for example the pyramid of a multiscale, is not
    described here, so the shape allows other fields."""

    model_config = ConfigDict(extra="allow")

    version: Literal["1.0"]
    """The OME-Zarr version of the node."""

    type: NodeType
    """The type of the node. It is not ``collection``."""

    id: str
    """The id of the node."""

    name: str | None = None
    """The name of the node, for a person to read."""

    extensionManifest: tuple[Extension1x, ...] = ()
    """The extensions that the document uses."""

    traits: tuple[Trait1x, ...] = ()
    """The traits of the node."""

    @field_validator("type")
    @classmethod
    def _is_not_a_collection(cls, type: str) -> str:
        if type == "collection":
            raise ValueError("a collection has its own shape")
        return type


class NodeDocument1x(Model):
    """The document of a 1.x node that is not a collection: the attributes of
    the Zarr group of the node. It holds the node under the key ``ome``."""

    ome: Node1x
    """The node."""
