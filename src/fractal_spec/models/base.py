"""The base of every shape."""

from pydantic import BaseModel, ConfigDict


class Model(BaseModel):
    """A shape. An unknown field is an error, and a value does not change.

    The docstring under a field is the description of the field in the schema.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, use_attribute_docstrings=True)
