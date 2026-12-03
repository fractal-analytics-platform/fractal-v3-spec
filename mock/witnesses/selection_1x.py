"""The witness of the selection chapter, for OME-Zarr 1.x.

The dataset is the dataset of the apply witness: a ``convert`` step created the
plate, the well and three images, and a ``segment`` step created the label
``nuclei`` from the first image only. A step ``measure`` selects its nodes from the node
records. See ``docs/selection.md``.

    uv run python -m mock.witnesses.selection_1x
"""

import shutil
from pathlib import Path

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
    # The mock declares no output yet, so the definition says nothing about them.
    other_outputs=True,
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
        # The label that was created from the image of the job.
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
        # An image with the name ``reference`` in the same well. The well has
        # none, so this optional node argument gets no node.
        "reference": {
            "type": "related",
            "path": [
                {
                    "type": "sibling_of",
                    "steps": ["convert"],
                    "where": [{"type": "equals", "attribute": "name", "value": "reference"}],
                }
            ],
        },
        # The label that was created from the well above the image, through the
        # image: a walk of two filters, with a predicate in the middle.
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


def run(root: str) -> tuple[list, list[str], list[str], list, list[str]]:
    """Run the apply witness in ``root``, then resolve the step. Return the
    jobs, the blocked candidates (the images with no label), the refused
    candidates of a wider step, and the jobs and the excluded nodes of the step
    with an arm and an exclude."""

    # 1. The node records after the two steps: the records of the node witness
    #    and the record of the new label.
    _, records, result = apply(root)
    records = [*records, *result.records]

    # 2. Resolve the step: one job for each image of row A. The step
    #    ``segment`` created a label from the first image only. So the engine
    #    creates the job of the first image. The required node argument ``label``
    #    gets no node for the other two images, and their jobs are blocked
    #    jobs.
    jobs, _, blocked, _ = resolve_step(Step.model_validate(STEP), DEFINITION, records)
    for nodes, _ in jobs:
        for name, node in nodes.items():
            if isinstance(node, list):
                print(f"{name}: {[one.path for one in node]}")
            else:
                print(f"{name}: {node.path if node else 'no node'}")
    print(f"blocked: {[reason for _, reason in blocked]}")

    # 3. Without the predicate on the role, the primary selection selects the
    #    plate and the well too. The engine refuses these two jobs, and not
    #    the run. The engine creates the job of the first image.
    wide = Step.model_validate({**STEP, "primary": {"type": "from", "steps": ["convert"]}})
    made, _, _, refused = resolve_step(wide, DEFINITION, records)
    print(f"created: {[nodes['image'].path for nodes, _ in made]}")
    print(f"refused: {[reason for _, reason in refused]}")

    # 4. The step with one arm and an exclude. The arm holds for the first image,
    #    and its job takes the parameters of the arm. The exclude names the other
    #    two images. They are not candidates of the step, so they are not blocked
    #    candidates any more.
    first = jobs[0][0]["image"]
    arms = [{"when": {"nodes": [{"path": first.path}]}, "parameters": {"threshold": 0.2}}]
    exclude = [{"nodes": [{"path": node.path} for node, _ in blocked]}]
    with_arms = Step.model_validate(
        {**STEP, "parameters": {"threshold": 0.5}, "arms": arms, "exclude": exclude}
    )
    armed, excluded, _, _ = resolve_step(with_arms, DEFINITION, records)
    print(f"created: {[(nodes['image'].path, parameters) for nodes, parameters in armed]}")
    print(f"excluded: {[reason for _, reason in excluded]}")

    return jobs, blocked, refused, armed, excluded


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
