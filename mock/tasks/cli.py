"""A tool of a Python task: read the task input, call the task function, and
write the task output.

The contract of a task is the two documents and the command. This tool lets a
Python developer write a function. A task in another language reads and writes
the documents itself.
"""

import json
import sys
from collections.abc import Callable
from pathlib import Path

from fractal_spec.models.task.common import ScanInput, TaskInput


def run_task(function: Callable) -> None:
    """Run ``function`` as the command-line program of a task. The last two arguments of the
    command are the file of the task input and the file of the task output."""
    input_file, output_file = sys.argv[-2:]
    task_input = TaskInput.model_validate_json(Path(input_file).read_text())
    changesets = function(
        **{task_input.primary.name: task_input.primary.node},
        **task_input.secondary,
        parameters=task_input.parameters,
    )
    output = {"changesets": [change.model_dump() for change in changesets]}
    Path(output_file).write_text(json.dumps(output, indent=2) + "\n")


def run_scan(function: Callable) -> None:
    """Run ``function`` as the command-line program of a scan task. The last two arguments of
    the command are the file of the scan input and the file of the task output."""
    input_file, output_file = sys.argv[-2:]
    scan_input = ScanInput.model_validate_json(Path(input_file).read_text())
    changesets = function(
        dataset_folder=scan_input.dataset_folder, parameters=scan_input.parameters
    )
    output = {"changesets": [change.model_dump() for change in changesets]}
    Path(output_file).write_text(json.dumps(output, indent=2) + "\n")
