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


AnyPredicate = Annotated[Exists | NotExists | Equals | NotEquals, Field(discriminator="type")]
"""One predicate of a selection."""


class Filter(Model):
    """What every step of a path has: a filter of the set that the step gives. A
    node stays when one of the named steps made it and every predicate holds."""

    steps: tuple[str, ...] = ()
    """The ids of the steps that made the nodes. Empty: the nodes of every step."""

    where: tuple[AnyPredicate, ...] = ()
    """The predicates. Every predicate must hold for a node."""


class SiblingOf(Filter):
    """One step of a path: the other nodes with the same parent."""

    type: Literal["sibling_of"]
    """The form of the step."""


class DescendantOf(Filter):
    """One step of a path: every node under the node, at every level."""

    type: Literal["descendant_of"]
    """The form of the step."""


class AncestorOf(Filter):
    """One step of a path: every node above the node, at every level."""

    type: Literal["ancestor_of"]
    """The form of the step."""


class DerivedFrom(Filter):
    """One step of a path: the nodes whose provenance has the node as an input,
    primary or secondary."""

    type: Literal["derived_from"]
    """The form of the step."""


PathStep = Annotated[
    SiblingOf | DescendantOf | AncestorOf | DerivedFrom, Field(discriminator="type")
]
"""One step of the path of a related selection."""


class DatasetSelection(Model):
    """The dataset itself. It is one node, so a primary node argument with this
    selection gives one job."""

    type: Literal["dataset"]
    """The form of the selection."""


class FromSelection(Model):
    """The nodes that one or more steps made: the nodes whose provenance names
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
    """The steps of the walk, in order. Each one maps a set of nodes to a set of
    nodes and filters it. The selection gives the nodes that stay after the last
    step."""

    @model_validator(mode="after")
    def _the_last_step_names_its_steps(self):
        if not self.path[-1].steps:
            raise ValueError("the last step of a path must name its steps")
        return self


PrimarySelection = Annotated[DatasetSelection | FromSelection, Field(discriminator="type")]
"""The selection of a primary node argument."""

Selection = Annotated[
    DatasetSelection | FromSelection | RelatedSelection, Field(discriminator="type")
]
"""A selection: how a step finds the node of one node argument."""
