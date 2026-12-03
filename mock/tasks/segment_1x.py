"""An example task for OME-Zarr 1.x: create a label of an image.

The task computes nothing. It shows what a task receives, what it writes on disk,
and what it returns. The body of ``segment`` is in the order of
``docs/changeset.md``.

    python -m mock.tasks.segment_1x <task input> <task output>
"""

import json
import shutil
import uuid
from pathlib import Path, PurePosixPath

from pydantic import validate_call

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.v1x import Changeset1x, CreatedNode1x
from fractal_spec.models.node.common import FractalTrait, NodeRef, ResolvedNodeRef
from fractal_spec.models.task.common import (
    Accepts,
    PrimaryArgument,
    SecondaryArgument,
    TaskDefinition,
)
from mock.tasks.cli import run_task


class SegmentParameters(Model):
    """The parameters of the ``segment`` task."""

    label_name: str = "nuclei"
    """The name of the new label."""


# What the task package declares about this task.
DEFINITION = TaskDefinition(
    name="segment",
    command="python -m mock.tasks.segment_1x",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="image", accepts=Accepts(type="multiscale")),
    secondary={"container": SecondaryArgument(accepts=Accepts(type="collection"))},
    parameters=SegmentParameters.model_json_schema(),
    # The mock declares no output yet, so the definition says nothing about them.
    other_outputs=True,
)


@validate_call
def segment(
    *, image: ResolvedNodeRef, container: ResolvedNodeRef, parameters: SegmentParameters
) -> list[Changeset1x]:
    name = parameters.label_name

    # 1. Write the new node. The label goes inside ``container``. In 1.x the
    #    folder of a label is free. Here it is in the folder of the collection.
    #    The path is relative to the dataset. The task creates the id.
    image_name = PurePosixPath(image.path).stem
    path = f"{container.path}/{image_name}_{name}.zarr"
    id = str(uuid.uuid4())
    folder = Path(image.dataset) / path

    # The task can find data at this folder. Then it reads the list of the
    # collection. When an entry has the path of the label, the node exists and
    # the task ends with an error. When no entry has it, a job that stopped left
    # the data, and the task replaces the data.
    if folder.exists():
        document = json.loads((Path(container.absolute_path) / "collection.json").read_text())
        hrefs = [entry["path"]["href"] for entry in document["ome"]["nodes"]]
        if f"{image_name}_{name}.zarr" in hrefs:
            raise SystemExit(f"{path} is a node of the dataset already")
        shutil.rmtree(folder)
    folder.mkdir(parents=True)

    # The label is a Zarr group with the 1.x metadata of a multiscale. The
    # ``labels`` trait is provisional.
    group = {
        "zarr_format": 3,
        "node_type": "group",
        "attributes": {
            "ome": {
                "version": "1.0",
                "type": "multiscale",
                "id": id,
                "name": name,
                "traits": [{"type": "labels"}],
            }
        },
    }
    (folder / "zarr.json").write_text(json.dumps(group, indent=2) + "\n")

    # The task does not write in the collection. The apply lists the label there.

    # 2. Return one changeset for the one new node.
    return [
        Changeset1x(
            type="add_node",
            node=CreatedNode1x(
                type="multiscale",
                id=id,
                name=name,
                path=path,
                fractal=FractalTrait(role="label"),
            ),
            inside=NodeRef(path=container.path, id=container.id),
        )
    ]


if __name__ == "__main__":
    run_task(segment)
