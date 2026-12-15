"""Static call-site audit.

Importing a module is not enough: a typo such as ``progress.get_streak`` only
fails when that line runs, which is exactly how the dashboard broke in
production while every unit test passed. This test walks every attribute
access on an imported backend module and asserts the attribute exists.
"""

from __future__ import annotations

import ast
import importlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCAN = [ROOT / "backend", ROOT / "views", ROOT / "app.py"]


def _files() -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for target in SCAN:
        if target.is_file():
            files.append(target)
        else:
            files.extend(target.rglob("*.py"))
    return [path for path in files if "__pycache__" not in path.parts]


def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception:  # noqa: BLE001 - imported names may be objects, not modules
        return None


def test_backend_module_attributes_exist() -> None:
    missing: list[str] = []
    for path in _files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        aliases: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("backend"):
                for alias in node.names:
                    aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("backend"):
                        aliases[alias.asname or alias.name.split(".")[0]] = alias.name

        for node in ast.walk(tree):
            if not isinstance(node, ast.Attribute):
                continue
            base = node.value
            if not isinstance(base, ast.Name) or base.id not in aliases:
                continue
            module = _module(aliases[base.id])
            if module is None:
                continue
            if not hasattr(module, node.attr):
                missing.append(
                    f"{path.relative_to(ROOT)}:{node.lineno}: "
                    f"{base.id}.{node.attr} (module {aliases[base.id]})"
                )

    assert not missing, "Calls to attributes that do not exist:\n" + "\n".join(sorted(set(missing)))
