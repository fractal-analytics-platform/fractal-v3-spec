"""The rules of the repository itself."""

import ast
from pathlib import Path

from fractal_spec.generate import stale

ROOT = Path(__file__).parent.parent


def _imports(folder: Path) -> set[str]:
    """The modules that the Python files of ``folder`` import."""
    names = set()
    for file in folder.rglob("*.py"):
        for node in ast.walk(ast.parse(file.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module)
            elif isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
    return names


def test_the_schemas_are_generated_from_the_models():
    assert stale(ROOT / "schemas") == [], "run: uv run python -m fractal_spec.generate"


def test_the_specification_does_not_import_the_mock():
    imports = _imports(ROOT / "src" / "fractal_spec")
    assert not [name for name in imports if name.split(".")[0] == "mock"]


def test_the_framework_and_the_tasks_of_the_mock_do_not_import_each_other():
    assert not [name for name in _imports(ROOT / "mock" / "framework") if "mock.tasks" in name]
    assert not [name for name in _imports(ROOT / "mock" / "tasks") if "mock.framework" in name]
