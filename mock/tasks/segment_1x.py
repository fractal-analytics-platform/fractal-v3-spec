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
from fractal_spec.models.changeset.v1x import AddNode1x, CreatedNode1x
from fractal_spec.models.node.common import FractalTrait, NodeRef, ResolvedNodeRef
from fractal_spec.models.task.common import (
    Accepts,
    ExactOutput,
    PrimaryArgument,
    SecondaryArgument,
    TaskDefinition,
)
from mock.tasks.cli import run_task


class SegmentParameters(Model):
    """The parameters of the ``segment`` task."""

    label_name: str
    """The name of the new label. The template of the output reads it, so it has
    no default value."""


# What the task package declares about this task.
DEFINITION = TaskDefinition(
    name="segment",
    command="python -m mock.tasks.segment_1x",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="image", accepts=Accepts(type="multiscale")),
    # The label goes inside ``container``, so the node argument is writable.
    secondary={"container": SecondaryArgument(accepts=Accepts(type="collection"), writable=True)},
    parameters=SegmentParameters.model_json_schema(),
    # One exact output: the task creates exactly this label for each job.
    outputs={
        "label": ExactOutput(
            promise="exact",
            type="multiscale",
            role="label",
            in_="container",
            name="{image.name}_{label_name}",
            path="{image.name}_{label_name}.zarr",
        )
    },
    other_outputs=False,
)


@validate_call
def segment(
    *, image: ResolvedNodeRef, container: ResolvedNodeRef, parameters: SegmentParameters
) -> list[AddNode1x]:
    label_name = parameters.label_name

    # 1. Write the new node. The label goes inside ``container``. In 1.x the
    #    folder of a label is free. Here it is in the folder of the collection.
    #    The path is relative to the dataset. The task creates the id.
    #    The name and the folder are the ones that the output declares.
    image_name = PurePosixPath(image.path).stem
    name = f"{image_name}_{label_name}"
    path = f"{container.path}/{name}.zarr"
    id = str(uuid.uuid4())
    folder = Path(image.dataset_folder) / path

    # The task can find data at this folder. Then it reads the list of the
    # collection. When an entry has the path of the label, the node exists and
    # the task ends with an error. When no entry has it, a job that stopped left
    # the data, and the task replaces the data.
    if folder.exists():
        document = json.loads((Path(container.absolute_path) / "collection.json").read_text())
        hrefs = [entry["path"]["href"] for entry in document["ome"]["nodes"]]
        if f"{name}.zarr" in hrefs:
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
        AddNode1x(
            type="add_node",
            output="label",
            node=CreatedNode1x(
                type="multiscale",
                id=id,
                name=name,
                path=path,
                fractal=FractalTrait(role="label"),
            ),
            parent=NodeRef(path=container.path, id=container.id),
        )
    ]


if __name__ == "__main__":
    run_task(segment)
