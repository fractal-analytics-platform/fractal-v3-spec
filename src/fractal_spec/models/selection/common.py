"""The selection shapes that every version and the server share."""

from typing import Annotated, Literal

from pydantic import ConfigDict, Field, JsonValue, field_validator, model_validator

from fractal_spec.models.base import Model

# --- the entries of ``from`` ---------------------------------------------------


class StepEntry(Model):
    """One entry of ``from``: the nodes of a step, or the nodes of one output of
    the step."""

    step: str
    """The id of the step. It is an earlier step of the workflow."""

    output: str | None = None
    """The name of an output of the task of the step. When it is empty, the entry
    gives every node of the step."""


class ScanEntry(Model):
    """One entry of ``from``: the nodes of the list of a scan, or the nodes of one
    output of the scan."""

    scan: str
    """The id of the scan. It is a scan of the workflow."""

    output: str | None = None
    """The name of an output of the scan task. When it is empty, the entry gives
    every node of the list of the scan."""


class DatasetEntry(Model):
    """One entry of ``from``: the dataset itself, which is one node."""

    dataset: Literal[True]
    """Always true."""


class SourceEntry(Model):
    """One entry of ``from``: the nodes that the entries of a source of the
    workflow give."""

    source: str
    """The name of the source."""


# --- the predicates on an attribute --------------------------------------------


class Predicate(Model):
    """What every predicate on an attribute has: the attribute that it reads in
    the node record."""

    attribute: str
    """``type``, ``name``, ``role``, ``path``, or ``values.<key>`` for a free
    value of the Fractal trait. A free value is read on the node, or on the
    nearest ancestor that has the key."""

    @field_validator("attribute")
    @classmethod
    def _the_attribute_is_in_the_node_record(cls, attribute: str) -> str:
        is_value = attribute.startswith("values.") and len(attribute) > len("values.")
        if attribute not in ("type", "name", "role", "path") and not is_value:
            raise ValueError("an attribute is type, name, role, path or values.<key>")
        return attribute


class Exists(Predicate):
    """The attribute is present."""

    type: Literal["exists"]
    """The form of the predicate."""


class Equals(Predicate):
    """The attribute has this value, or one of the values of a list."""

    type: Literal["equals"]
    """The form of the predicate."""

    value: JsonValue
    """The value that the attribute must have. With a list, the attribute must
    have one of the values of the list."""


# --- a condition on attributes -------------------------------------------------


class AttributeAllOf(Model):
    """A condition on attributes that holds when every condition of the list
    holds."""

    all: tuple["AttributeCondition", ...] = Field(min_length=1)
    """The conditions."""


class AttributeAnyOf(Model):
    """A condition on attributes that holds when at least one condition of the
    list holds."""

    any: tuple["AttributeCondition", ...] = Field(min_length=1)
    """The conditions."""


class AttributeNot(Model):
    """A condition on attributes that holds when the condition inside does not
    hold."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    not_: "AttributeCondition" = Field(alias="not")
    """The condition."""


AttributeCondition = AttributeAllOf | AttributeAnyOf | AttributeNot | Exists | Equals
"""A condition that reads only attributes of the node record."""

AttributeWhere = AttributeCondition | tuple[AttributeCondition, ...]
"""What a ``where`` on attributes holds: one condition, or a list. Every condition
of a list must hold."""


# --- the predicate on the derived nodes, and a condition -----------------------


class HasDerived(Model):
    """A job created, from the node, at least one node that ``from`` gives and
    for which the condition holds."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    type: Literal["has_derived"]
    """The form of the predicate."""

    from_: tuple[StepEntry | ScanEntry | SourceEntry, ...] = Field(alias="from", min_length=1)
    """The steps, the scans, their outputs or the sources that created the derived
    nodes."""

    where: AttributeWhere = ()
    """The condition on a derived node."""


class FilterRef(Model):
    """A condition that holds when the condition of a filter of the workflow
    holds."""

    filter: str
    """The name of the filter."""


class AllOf(Model):
    """A condition that holds when every condition of the list holds."""

    all: tuple["Condition", ...] = Field(min_length=1)
    """The conditions."""


class AnyOf(Model):
    """A condition that holds when at least one condition of the list holds."""

    any: tuple["Condition", ...] = Field(min_length=1)
    """The conditions."""


class Not(Model):
    """A condition that holds when the condition inside does not hold."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    not_: "Condition" = Field(alias="not")
    """The condition."""


Condition = AllOf | AnyOf | Not | Exists | Equals | HasDerived | FilterRef
"""A condition on a node: one predicate, the name of a filter, or conditions that
``all``, ``any`` and ``not`` join."""

Where = Condition | tuple[Condition, ...]
"""What a ``where`` holds: one condition, or a list. Every condition of a list
must hold."""


# --- the relations of a related selection ----------------------------------------


class Relation(Model):
    """What every relation has: a limit on the set that the relation returns. A node
    stays when ``from`` gives it and the condition holds."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    from_: tuple[StepEntry | ScanEntry | SourceEntry, ...] = Field(alias="from", min_length=1)
    """The steps, the scans, their outputs or the sources that created the nodes."""

    where: Where = ()
    """The condition on a node."""


class SiblingOf(Relation):
    """One relation: the other nodes with the same parent."""

    type: Literal["sibling_of"]
    """The form of the relation."""


class DescendantOf(Relation):
    """One relation: every node under the node, at every level."""

    type: Literal["descendant_of"]
    """The form of the relation."""


class AncestorOf(Relation):
    """One relation: every node above the node, at every level."""

    type: Literal["ancestor_of"]
    """The form of the relation."""


class DerivedFrom(Relation):
    """One relation: the nodes whose provenance has the node as an input, primary
    or secondary."""

    type: Literal["derived_from"]
    """The form of the relation."""


AnyRelation = Annotated[
    SiblingOf | DescendantOf | AncestorOf | DerivedFrom, Field(discriminator="type")
]
"""One relation of a related selection."""


# --- the selection -------------------------------------------------------------


class FromSelection(Model):
    """The nodes that the entries of ``from`` give, and for which the condition
    holds."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    from_: tuple[StepEntry | ScanEntry | DatasetEntry | SourceEntry, ...] = Field(
        alias="from", min_length=1
    )
    """The entries. The selection takes the nodes of all of them."""

    where: Where = ()
    """The condition on a node."""

    @model_validator(mode="after")
    def _an_entry_is_named_once(self):
        if len(set(self.from_)) != len(self.from_):
            raise ValueError("a selection names an entry twice")
        return self


class RelatedSelection(Model):
    """The nodes that a walk reaches from a node of the job. Only a secondary
    node argument has this selection."""

    related: tuple[AnyRelation, ...] = Field(min_length=1)
    """The relations of the walk, in order. Each one maps a set of nodes to a set of
    nodes and limits it. The selection selects the nodes that stay after the last
    relation."""

    anchor: str | None = None
    """Where the walk starts. Empty: the primary node of the job. A name: the
    node of that secondary node argument of the same step."""


PrimarySelection = FromSelection
"""The selection of a primary node argument."""

Selection = FromSelection | RelatedSelection
"""A selection: how a step finds the node of one node argument."""


# --- the selection counts ------------------------------------------------------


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
    """The candidates: the nodes that the primary selection selects."""

    final: bool
    """True when every answer of the selections of the step is final. False when
    a later apply can change a count."""

    secondary: dict[str, tuple[NodeCounts, ...]] = Field(default_factory=dict)
    """The counts of each secondary selection, by name. A ``related`` selection
    has one count after each relation of its walk. Another selection has one
    count."""
