"""The workflow shapes that every version and the server share."""

from typing import Literal

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import NodeRef
from fractal_spec.models.selection.common import (
    AnyPredicate,
    FromSelection,
    PrimarySelection,
    RelatedSelection,
    Selection,
)
from fractal_spec.models.task.common import TaskRef


class WhenNodes(Model):
    """The condition of an arm, as a list of node references."""

    nodes: tuple[NodeRef, ...] = Field(min_length=1)
    """The node references. The condition holds when the primary node of the job
    is one of them."""


class WhenPredicates(Model):
    """The condition of an arm, as a list of predicates."""

    where: tuple[AnyPredicate, ...] = Field(min_length=1)
    """The predicates. The condition holds when every predicate holds for the
    primary node of the job."""


class Arm(Model):
    """An arm of a step: a condition on the primary node of a job, with values
    of the parameters."""

    when: WhenNodes | WhenPredicates
    """The condition on the primary node of the job."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task, for a job of this arm. The arm
    takes no value from the parameters of the step."""


class SkipArm(Model):
    """An arm of a step that gives ``skip``: the engine makes no job for a
    primary node that the condition holds for."""

    when: WhenNodes | WhenPredicates
    """The condition on the primary node of the job."""

    skip: Literal[True]
    """The engine does not make the job."""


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
    each node that it gives."""

    secondary: dict[str, Selection] = Field(default_factory=dict)
    """The selection of each secondary node argument, by name."""

    arms: tuple[Arm | SkipArm, ...] = ()
    """The arms, in order. The first arm that holds gives the parameters of a
    job, or skips the job. When no arm holds, the job takes the parameters of
    the step."""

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
            for selection in [step.primary, *step.secondary.values()]:
                named = []
                if isinstance(selection, FromSelection):
                    named = [*selection.steps]
                if isinstance(selection, RelatedSelection):
                    named = [one for path_step in selection.path for one in path_step.steps]
                for one in named:
                    if one not in earlier:
                        raise ValueError(f"{step.id} selects from {one}: not an earlier step")
            earlier.add(step.id)
        return self
