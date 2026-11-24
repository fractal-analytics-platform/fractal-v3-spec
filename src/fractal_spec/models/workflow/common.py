"""The workflow shapes that every version and the server share."""

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.selection.common import FromSelection, Selection
from fractal_spec.models.task.common import TaskRef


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

    primary: Selection
    """The selection of the primary node argument. The step runs one job for
    each node that it gives."""

    secondary: dict[str, Selection] = Field(default_factory=dict)
    """The selection of each secondary node argument, by name."""

    @model_validator(mode="after")
    def _a_relation_starts_at_a_node_of_the_step(self):
        if getattr(self.primary, "relation", None) is not None:
            raise ValueError("the primary selection has no relation")
        anchors = {
            name: selection.relation.anchor
            for name, selection in self.secondary.items()
            if getattr(selection, "relation", None) is not None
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
                if isinstance(selection, FromSelection):
                    for named in selection.steps:
                        if named not in earlier:
                            raise ValueError(f"{step.id} selects from {named}: not an earlier step")
            earlier.add(step.id)
        return self
