"""An example scan task for OME-Zarr 0.5: one unit for each file of a folder.

A scan task looks at the outside of the dataset and takes no node. This one
returns one unit, an auxiliary node, for each file of the folder ``raw_path``.
It returns every file that it sees, each time. It writes nothing on disk. The
changeset of an auxiliary node is the same in 0.5 and in 1.x. See
``docs/scan.md``.

    python -m mock.tasks.find_units_05 <scan input> <task output>
"""

from pathlib import Path

from pydantic import validate_call

from fractal_spec.models.base import Model
from fractal_spec.models.changeset.common import AddValue
from fractal_spec.models.node.common import FractalTrait, NodeRef
from fractal_spec.models.task.common import ScanMaybeOutput, ScanTask
from mock.tasks.cli import run_scan


class FindUnitsParameters(Model):
    """The parameters of the ``find_units`` scan task."""

    raw_path: str
    """The folder outside the dataset that holds the raw files."""


# What the task package declares about this scan task. A scan task has no node
# argument, and an output has no ``in``.
DEFINITION = ScanTask(
    name="find_units",
    command="python -m mock.tasks.find_units_05",
    ome_zarr_version="0.5",
    parameters=FindUnitsParameters.model_json_schema(),
    outputs={"unit": ScanMaybeOutput(promise="maybe", type="auxiliary", role="unit")},
    other_outputs=False,
)


@validate_call
def find_units(*, dataset_folder: str, parameters: FindUnitsParameters) -> list[AddValue]:
    # 1. Look at the outside of the dataset: the files of the folder.
    files = sorted(Path(parameters.raw_path).iterdir())

    # 2. Return one changeset for each file. The unit goes inside the dataset.
    #    The value says what one job converts, and holds the size of the file as
    #    a stamp: a file that changed gives a unit with another hash.
    return [
        AddValue(
            type="add_value",
            output="unit",
            key=file.stem,
            parent=NodeRef(path="."),
            fractal=FractalTrait(role="unit"),
            value={"file": str(file), "size": file.stat().st_size},
        )
        for file in files
    ]


if __name__ == "__main__":
    run_scan(find_units)
