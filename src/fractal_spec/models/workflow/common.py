"""The workflow shapes that every version and the server share."""

from pydantic import JsonValue, model_validator

from fractal_spec.models.base import Model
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
