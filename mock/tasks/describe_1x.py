"""An example task for OME-Zarr 1.x: read an image and print one line of text.

The task has the primary node argument, one optional secondary node argument and one
parameter. It creates no node, so it returns no changeset, and the harness refuses
its job. The task shows the task input only.

    python -m mock.tasks.describe_1x <task input> <task output>
"""

import json
from pathlib import Path

from pydantic import validate_call

from fractal_spec.models.base import Model
from fractal_spec.models.node.common import ResolvedNodeRef
from fractal_spec.models.task.common import (
    Accepts,
    PrimaryArgument,
    SecondaryArgument,
    TaskDefinition,
)
from mock.tasks.cli import run_task


class DescribeParameters(Model):
    """The parameters of the ``describe`` task."""

    word: str = "image"
    """The word that starts the text."""


# What the task package declares about this task.
DEFINITION = TaskDefinition(
    name="describe",
    command="python -m mock.tasks.describe_1x",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="image", accepts=Accepts(type="multiscale")),
    secondary={"well": SecondaryArgument(accepts=Accepts(type="collection"), optional=True)},
    parameters=DescribeParameters.model_json_schema(),
    # The mock declares no output yet, so the definition says nothing about them.
    other_outputs=True,
)


@validate_call
def describe(
    *,
    image: ResolvedNodeRef,
    well: ResolvedNodeRef | None = None,
    parameters: DescribeParameters,
) -> list:
    # 1. Read the image. The task opens ``absolute_path`` and joins nothing.
    #    In 1.x a node has its name directly.
    document = json.loads((Path(image.absolute_path) / "zarr.json").read_text())
    ome = document["attributes"]["ome"]
    text = f"{parameters.word} {ome['name']} is OME-Zarr {ome['version']}"

    # 2. Read the well, if the job names one. A 1.x well is a collection with a
    #    ``well`` trait, and its document is ``collection.json``.
    if well is None:
        print(f"{text}, no well given")
    else:
        document = json.loads((Path(well.absolute_path) / "collection.json").read_text())
        is_well = any(trait["type"] == "well" for trait in document["ome"].get("traits", []))
        print(f"{text}, {'in a well' if is_well else 'not in a well'}")

    # 3. The task created no node, so it returns no changeset. The harness refuses
    #    the job for this.
    return []


if __name__ == "__main__":
    run_task(describe)
