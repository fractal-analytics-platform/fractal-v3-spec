"""The selection shapes that every version and the server share."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue, field_validator, model_validator

from fractal_spec.models.base import Model


class Predicate(Model):
    """What every predicate has: the attribute that it reads in the node record."""

    attribute: str
    """``type``, ``name``, ``role``, or ``values.<key>`` for a free value of the
    Fractal trait. A free value is read on the node, or on the nearest ancestor
    that has the key."""

    @field_validator("attribute")
    @classmethod
    def _the_attribute_is_in_the_node_record(cls, attribute: str) -> str:
        is_value = attribute.startswith("values.") and len(attribute) > len("values.")
        if attribute not in ("type", "name", "role") and not is_value:
            raise ValueError("an attribute is type, name, role or values.<key>")
        return attribute


class Exists(Predicate):
    """The attribute is present."""

    type: Literal["exists"]
    """The form of the predicate."""


class NotExists(Predicate):
    """The attribute is absent."""

    type: Literal["not_exists"]
    """The form of the predicate."""


class Equals(Predicate):
    """The attribute has this value."""

    type: Literal["equals"]
    """The form of the predicate."""

    value: JsonValue
    """The value that the attribute must have."""


class NotEquals(Predicate):
    """The attribute has another value, or is absent."""

    type: Literal["not_equals"]
    """The form of the predicate."""

    value: JsonValue
    """The value that the attribute must not have."""


AttributePredicate = Annotated[Exists | NotExists | Equals | NotEquals, Field(discriminator="type")]
"""A predicate that reads one attribute of the node record."""


class Derived(Model):
    """What a predicate on the derived nodes has: the steps that created them, and
    the predicates on them."""

    steps: tuple[str, ...] = Field(min_length=1)
    """The ids of the steps that created the derived nodes. Each one is an earlier
    step of the workflow."""

    where: tuple[AttributePredicate, ...] = ()
    """The predicates on a derived node. Every predicate must hold."""


class HasDerived(Derived):
    """A named step created, from the node, at least one node for which every
    predicate holds."""

    type: Literal["has_derived"]
    """The form of the predicate."""


class HasNoDerived(Derived):
    """No named step created, from the node, a node for which every predicate
    holds."""

    type: Literal["has_no_derived"]
    """The form of the predicate."""


AnyPredicate = Annotated[
    Exists | NotExists | Equals | NotEquals | HasDerived | HasNoDerived,
    Field(discriminator="type"),
]
"""One predicate of a selection."""


class Filter(Model):
    """What every filter of a path has: a limit on the set that the filter returns.
    A node stays when one of the named steps created it and every predicate holds."""

    steps: tuple[str, ...] = Field(min_length=1)
    """The ids of the steps that created the nodes. Each one is an earlier step of
    the workflow."""

    where: tuple[AnyPredicate, ...] = ()
    """The predicates. Every predicate must hold for a node."""


class SiblingOf(Filter):
    """One filter of a path: the other nodes with the same parent."""

    type: Literal["sibling_of"]
    """The form of the filter."""


class DescendantOf(Filter):
    """One filter of a path: every node under the node, at every level."""

    type: Literal["descendant_of"]
    """The form of the filter."""


class AncestorOf(Filter):
    """One filter of a path: every node above the node, at every level."""

    type: Literal["ancestor_of"]
    """The form of the filter."""


class DerivedFrom(Filter):
    """One filter of a path: the nodes whose provenance has the node as an input,
    primary or secondary."""

    type: Literal["derived_from"]
    """The form of the filter."""


PathStep = Annotated[
    SiblingOf | DescendantOf | AncestorOf | DerivedFrom, Field(discriminator="type")
]
"""One filter of the path of a related selection."""


class DatasetSelection(Model):
    """The dataset itself. It is one node, so a primary node argument with this
    selection has one job."""

    type: Literal["dataset"]
    """The form of the selection."""


class FromSelection(Model):
    """The nodes that one or more steps created: the nodes whose provenance names
    one of the steps, and for which every predicate holds."""

    type: Literal["from"]
    """The form of the selection."""

    steps: tuple[str, ...] = Field(min_length=1)
    """The ids of the steps. Each one is an earlier step of the workflow."""

    where: tuple[AnyPredicate, ...] = ()
    """The predicates. Every predicate must hold for a node."""

    @model_validator(mode="after")
    def _a_step_is_named_once(self):
        if len(set(self.steps)) != len(self.steps):
            raise ValueError("a selection names a step twice")
        return self


class RelatedSelection(Model):
    """The nodes that a walk reaches from a node of the job. Only a secondary
    node argument has this selection."""

    type: Literal["related"]
    """The form of the selection."""

    anchor: str | None = None
    """Where the walk starts. Empty: the primary node of the job. A name: the
    node of that secondary node argument of the same step."""

    path: tuple[PathStep, ...] = Field(min_length=1)
    """The filters of the walk, in order. Each one maps a set of nodes to a set of
    nodes and filters it. The selection selects the nodes that stay after the last
    filter."""


PrimarySelection = Annotated[DatasetSelection | FromSelection, Field(discriminator="type")]
"""The selection of a primary node argument."""

Selection = Annotated[
    DatasetSelection | FromSelection | RelatedSelection, Field(discriminator="type")
]
"""A selection: how a step finds the node of one node argument."""


class NodeCounts(Model):
    """For how many primary nodes a selection selects no node, one node, or two
    or more nodes."""

    none: int = Field(ge=0)
    """The primary nodes that get no node."""

    one: int = Field(ge=0)
    """The primary nodes that get one node."""

    many: int = Field(ge=0)
    """The primary nodes that get two or more nodes."""


class SelectionCounts(Model):
    """The selection counts of one step: what its selections select from the
    records as they are now. The engine returns them before a run."""

    step: str
    """The id of the step."""

    primary: int = Field(ge=0)
    """The candidates: the nodes that the primary selection selects, without the
    nodes that the ``exclude`` of the step takes out."""

    excluded: int = Field(default=0, ge=0)
    """The nodes that the ``exclude`` of the step takes out."""

    secondary: dict[str, tuple[NodeCounts, ...]] = Field(default_factory=dict)
    """The counts of each secondary selection, by name. A ``related`` selection
    has one count after each filter of its path. Another selection has one
    count."""
