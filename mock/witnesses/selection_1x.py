"""The witness of the selection chapter, for OME-Zarr 1.x.

The dataset is the dataset of the apply witness: a ``convert`` step made the
plate, the well and the image, and a ``segment`` step made the label
``nuclei`` from the image. A step ``measure`` selects its nodes from the node
records. See ``docs/selection.md``.

    uv run python -m mock.witnesses.selection_1x
"""

import shutil
from pathlib import Path

from fractal_spec.models.node.db import NodeRecord
from fractal_spec.models.task.common import (
    Accepts,
    PrimaryArgument,
    SecondaryArgument,
    TaskDefinition,
)
from fractal_spec.models.workflow.common import Step
from mock.framework.selection import resolve_step
from mock.witnesses.apply_1x import run as apply

OUT = Path(__file__).parent / "out" / "selection_1x"

# The task of the step. Only its node arguments matter here: the task does not run.
DEFINITION = TaskDefinition(
    name="measure",
    command="measure",
    ome_zarr_version="1.0",
    primary=PrimaryArgument(name="image", accepts=Accepts(type="multiscale")),
    secondary={
        "label": SecondaryArgument(accepts=Accepts(type="multiscale")),
        "well": SecondaryArgument(accepts=Accepts(type="collection")),
        "labels": SecondaryArgument(accepts=Accepts(type="multiscale"), many=True),
        "label_again": SecondaryArgument(accepts=Accepts(type="multiscale")),
        "reference": SecondaryArgument(accepts=Accepts(type="multiscale"), optional=True),
    },
    parameters={"type": "object"},
)

# The step. The selections are the same in 0.5 and in 1.x.
STEP = {
    "id": "measure",
    "name": "Measure the nuclei",
    "task": {"package": "example-tasks", "name": "measure", "version": "1.0.0"},
    "parameters": {},
    # The images of row A. The row is a value of the well, above the image.
    "primary": {
        "type": "from",
        "steps": ["convert"],
        "where": [
            {"type": "equals", "attribute": "role", "value": "image"},
            {"type": "equals", "attribute": "values.row", "value": "A"},
        ],
    },
    "secondary": {
        # The label that was made from the image of the job.
        "label": {
            "type": "related",
            "path": [
                {
                    "type": "derived_from",
                    "steps": ["segment"],
                    "where": [{"type": "equals", "attribute": "name", "value": "nuclei"}],
                }
            ],
        },
        # The well above the image of the job.
        "well": {
            "type": "related",
            "path": [
                {
                    "type": "ancestor_of",
                    "steps": ["convert"],
                    "where": [{"type": "equals", "attribute": "role", "value": "well"}],
                }
            ],
        },
        # Every label under the well of the job. This node argument takes many
        # nodes, and its walk starts at the node of ``well``.
        "labels": {
            "type": "related",
            "anchor": "well",
            "path": [{"type": "descendant_of", "steps": ["segment"]}],
        },
        # Another image in the same well. The well has one image, so this
        # optional node argument gets no node.
        "reference": {
            "type": "related",
            "path": [
                {
                    "type": "sibling_of",
                    "steps": ["convert"],
                    "where": [{"type": "equals", "attribute": "role", "value": "image"}],
                }
            ],
        },
        # The label that was made from the well above the image, through the
        # image: a walk of two steps with a filter in the middle.
        "label_again": {
            "type": "related",
            "anchor": "well",
            "path": [
                {
                    "type": "descendant_of",
                    "steps": ["convert"],
                    "where": [{"type": "equals", "attribute": "role", "value": "image"}],
                },
                {"type": "derived_from", "steps": ["segment"]},
            ],
        },
    },
}


def run(
    root: str,
) -> tuple[list[dict[str, NodeRecord | list[NodeRecord] | None]], list[str], list[str]]:
    """Run the apply witness in ``root``, then resolve the step. Return the
    nodes of each job, the blocked jobs after a second image with no label, and
    the refused jobs of a wider step."""

    # 1. The node records after the two steps: the records of the node witness
    #    and the record of the new label.
    _, records, result = apply(root)
    records = [*records, *result.records]

    # 2. Resolve the step: one job for each image of row A.
    jobs, _, _ = resolve_step(Step.model_validate(STEP), DEFINITION, records)
    for nodes in jobs:
        for name, node in nodes.items():
            if isinstance(node, list):
                print(f"{name}: {[one.path for one in node]}")
            else:
                print(f"{name}: {node.path if node else 'no node'}")

    # 3. A second image in the well, with no label. The required node argument
    #    ``label`` gets no node, so the job of the second image is a blocked
    #    job. The engine makes the job of the first image.
    second = jobs[0]["image"].model_copy(update={"path": "plate/A1/1.zarr", "name": "1"})
    made, blocked, _ = resolve_step(Step.model_validate(STEP), DEFINITION, [*records, second])
    print(f"made: {[nodes['image'].path for nodes in made]}")
    print(f"blocked: {blocked}")

    # 4. Without the predicate on the role, the primary selection gives the
    #    plate and the well too. The engine refuses these two jobs, and not
    #    the run. The engine makes the job of the image.
    wide = Step.model_validate({**STEP, "primary": {"type": "from", "steps": ["convert"]}})
    made, _, refused = resolve_step(wide, DEFINITION, records)
    print(f"made: {[nodes['image'].path for nodes in made]}")
    print(f"refused: {refused}")

    return jobs, blocked, refused


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
