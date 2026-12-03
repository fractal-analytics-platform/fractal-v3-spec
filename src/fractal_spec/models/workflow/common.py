"""The workflow shapes that every version and the server share."""

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.selection.common import (
    AllOf,
    AnyOf,
    HasDerived,
    Not,
    PrimarySelection,
    RelatedSelection,
    Selection,
    StepEntry,
    Where,
)
from fractal_spec.models.task.common import TaskRef


class WhenNodes(Model):
    """A condition on a primary node, as a list of node references. An arm and
    the ``exclude`` of a step use it."""

    nodes: tuple[NodeRef, ...] = Field(min_length=1)
    """The node references. The condition holds when the primary node is one of
    them."""


class WhenPredicates(Model):
    """A condition on a primary node, as a ``where``. An arm and the ``exclude``
    of a step use it."""

    where: Where
    """The condition on the primary node."""


class Arm(Model):
    """An arm of a step: a condition on the primary node of a job, with values
    of the parameters."""

    when: WhenNodes | WhenPredicates
    """The condition on the primary node of the job."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task, for a job of this arm. The arm
    takes no value from the parameters of the step."""


class Step(Model):
    """A step of a workflow."""

    id: str
    """The id of the step. The framework creates it from the name of the task,
    for example ``segment`` or ``segment-2``, and it never changes."""

    name: str
    """The name of the step. The user can change it."""

    task: TaskRef
    """The task of the step."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task."""

    primary: PrimarySelection
    """The selection of the primary node argument. The step runs one job for
    each node that it selects."""

    exclude: tuple[WhenNodes | WhenPredicates, ...] = ()
    """The conditions that take nodes out of the primary selection. A node is not
    a candidate of the step when one of the conditions holds for it."""

    secondary: dict[str, Selection] = Field(default_factory=dict)
    """The selection of each secondary node argument, by name."""

    temporary: bool = False
    """True when the nodes of the step are only for later steps. A complete run
    buries them."""

    arms: tuple[Arm, ...] = ()
    """The arms, in order. The first arm that holds gives the parameters of a
    job. When no arm holds, the job takes the parameters of the step."""

    @model_validator(mode="after")
    def _a_walk_starts_at_a_node_of_the_step(self):
        anchors = {
            name: selection.anchor
            for name, selection in self.secondary.items()
            if isinstance(selection, RelatedSelection)
        }
        for name in anchors:
            seen = [name]
            while (anchor := anchors.get(seen[-1])) is not None:
                if anchor not in self.secondary:
                    raise ValueError(f"the anchor {anchor} is not a secondary of the step")
                if anchor in seen:
                    raise ValueError(f"the anchors of {name} make a cycle")
                seen.append(anchor)
        return self


class Workflow(Model):
    """A workflow: an ordered list of steps."""

    steps: tuple[Step, ...]
    """The steps. A step comes after every step that it depends on."""

    @model_validator(mode="after")
    def _an_id_is_one_step(self):
        ids = [step.id for step in self.steps]
        if len(set(ids)) != len(ids):
            raise ValueError("two steps have the same id")
        return self

    @model_validator(mode="after")
    def _a_selection_names_earlier_steps(self):
        earlier = set()
        for step in self.steps:
            # Each place of the step that names steps: a selection, a filter of a
            # walk, a condition of the exclude, and the condition of an arm.
            places = [*step.exclude, *(arm.when for arm in step.arms)]
            for selection in [step.primary, *step.secondary.values()]:
                is_walk = isinstance(selection, RelatedSelection)
                places += selection.related if is_walk else [selection]
            named = []
            for place in places:
                # The entries of ``from``, then the ``has_derived`` of the condition,
                # at every level of the tree.
                entries = list(getattr(place, "from_", ()))
                conditions = [getattr(place, "where", ())]
                while conditions:
                    one = conditions.pop()
                    if isinstance(one, tuple):
                        conditions += one
                    elif isinstance(one, AllOf):
                        conditions += one.all
                    elif isinstance(one, AnyOf):
                        conditions += one.any
                    elif isinstance(one, Not):
                        conditions.append(one.not_)
                    elif isinstance(one, HasDerived):
                        entries += one.from_
                named += [entry.step for entry in entries if isinstance(entry, StepEntry)]
            for one in named:
                if one not in earlier:
                    raise ValueError(f"{step.id} selects from {one}: not an earlier step")
            earlier.add(step.id)
        return self
