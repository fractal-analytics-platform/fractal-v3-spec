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


Selection = Annotated[DatasetSelection | FromSelection, Field(discriminator="type")]
"""A selection: how a step finds the node of one node argument."""
