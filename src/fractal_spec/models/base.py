"""The base of every shape, and the names of the plain values."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    """A shape. An unknown field is an error, and a value does not change.

    The docstring under a field is the description of the field in the schema. A
    field whose JSON name is a Python keyword has an alias, for example ``from_``
    for ``from``.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        use_attribute_docstrings=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


Count = Annotated[int, Field(ge=0)]
"""A number of nodes, of jobs or of candidates."""

StepId = str
"""The id of a step of a workflow."""

ScanId = str
"""The id of a scan of a workflow."""

OutputName = str
"""The name of an output, in a task definition."""

DatasetName = str
"""The name of a dataset, as in the dataset record."""

AbsoluteFolder = str
"""An absolute folder, at the place of the dataset."""
