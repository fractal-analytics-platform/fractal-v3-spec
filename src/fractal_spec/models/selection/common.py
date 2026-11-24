"""The selection shapes that every version and the server share."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from fractal_spec.models.base import Model


class DatasetSelection(Model):
    """The dataset itself. It is one node, so a primary node argument with this
    selection gives one job."""

    type: Literal["dataset"]
    """The form of the selection."""


class FromSelection(Model):
    """The nodes that one or more steps made: the nodes whose provenance names
    one of the steps."""

    type: Literal["from"]
    """The form of the selection."""

    steps: tuple[str, ...] = Field(min_length=1)
    """The ids of the steps. Each one is an earlier step of the workflow."""

    @model_validator(mode="after")
    def _a_step_is_named_once(self):
        if len(set(self.steps)) != len(self.steps):
            raise ValueError("a selection names a step twice")
        return self


Selection = Annotated[DatasetSelection | FromSelection, Field(discriminator="type")]
"""A selection: how a step finds the node of one node argument."""
