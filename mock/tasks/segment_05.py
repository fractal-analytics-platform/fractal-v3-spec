"""An example task for OME-Zarr 0.5: create a label of an image.

The task computes nothing. It shows what a task receives, what it writes on disk,
and what it returns. The body of ``segment`` is in the order of
``docs/changeset.md``.

    python -m mock.tasks.segment_05 <task input> <task output>
"""

import json
import shutil
from pathlib import Path

from pydantic import validate_call

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.v0x import AddNode0x
from fractal_spec.models.node.common import NodeRef, ResolvedNodeRef
from fractal_spec.models.task.common import (
    Accepts,
    ExactOutput,
    PrimaryArgument,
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
    command="python -m mock.tasks.segment_05",
    ome_zarr_version="0.5",
    # In 0.5 a label goes inside its image, so the image is writable.
    primary=PrimaryArgument(name="image", accepts=Accepts(type="image"), writable=True),
    parameters=SegmentParameters.model_json_schema(),
    # One exact output: the task creates exactly this label for each job.
    outputs={
        "label": ExactOutput(
            promise="exact",
            type="label",
            role="label",
            in_="image",
            name="{label_name}",
            path="labels/{label_name}",
        )
    },
    other_outputs=False,
)


@validate_call
def segment(*, image: ResolvedNodeRef, parameters: SegmentParameters) -> list[AddNode0x]:
    name = parameters.label_name

    # 1. Write the new node. In 0.5 a label goes inside its image, and its
    #    folder is <image>/labels/<name>. The path is relative to the dataset.
    path = f"{image.path}/labels/{name}"
    folder = Path(image.dataset_folder) / path

    # The task can find data at this folder. Then it reads the list of the
    # image, the group <image>/labels. When the list names the label, the node
    # exists and the task ends with an error. When the list does not name it, a
    # job that stopped left the data, and the task replaces the data.
    if folder.exists():
        labels = folder.parent / "zarr.json"
        listed = (
            labels.exists()
            and name in json.loads(labels.read_text())["attributes"]["ome"]["labels"]
        )
        if listed:
            raise SystemExit(f"{path} is a node of the dataset already")
        shutil.rmtree(folder)
    (folder / "0").mkdir(parents=True)

    # The label is a Zarr group with the 0.5 metadata of a label.
    group = {
        "zarr_format": 3,
        "node_type": "group",
        "attributes": {
            "ome": {
                "version": "0.5",
                "multiscales": [
                    {
                        "name": name,
                        "axes": [{"name": "y", "type": "space"}, {"name": "x", "type": "space"}],
                        "datasets": [
                            {
                                "path": "0",
                                "coordinateTransformations": [{"type": "scale", "scale": [1, 1]}],
                            }
                        ],
                    }
                ],
                "image-label": {"source": {"image": "../../"}},
            }
        },
    }
    (folder / "zarr.json").write_text(json.dumps(group, indent=2) + "\n")

    # The label has one array, with no chunk files. It reads as zeros.
    array = {
        "zarr_format": 3,
        "node_type": "array",
        "shape": [4, 4],
        "data_type": "uint16",
        "chunk_grid": {"name": "regular", "configuration": {"chunk_shape": [4, 4]}},
        "chunk_key_encoding": {"name": "default"},
        "fill_value": 0,
        "codecs": [{"name": "bytes", "configuration": {"endian": "little"}}],
    }
    (folder / "0" / "zarr.json").write_text(json.dumps(array, indent=2) + "\n")

    # The task does not write in <image>/labels. The apply lists the label there.

    # 2. Return one changeset for the one new node.
    return [
        AddNode0x(
            type="add_label",
            output="label",
            name=name,
            path=path,
            parent=NodeRef(path=image.path),
        )
    ]


if __name__ == "__main__":
    run_task(segment)
