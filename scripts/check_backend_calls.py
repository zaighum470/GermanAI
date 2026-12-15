"""Static audit: attribute access on imported backend modules must exist.

Catches typos like ``progress.get_streak`` where the function was never
defined. Import-only, no network, no execution of app code.
"""

from __future__ import annotations

import ast
import importlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SCAN_DIRS = [ROOT / "backend", ROOT / "views", ROOT / "app.py"]

problems: list[str] = []


def python_files() -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for target in SCAN_DIRS:
        if target.is_file():
            files.append(target)
        else:
            files.extend(target.rglob("*.py"))
    return [f for f in files if "__pycache__" not in f.parts]


def resolve_module(name: str):
    """Return the module for ``name`` if it is importable, else None."""
    try:
        return importlib.import_module(name)
    except Exception:
        return None


for path in python_files():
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
        target = aliases[base.id]
        # The imported name may be a module (then it is the namespace to check)
        # or an object/function (then it has no attributes we can verify).
        module = resolve_module(target)
        if module is None:
            continue
        if hasattr(module, node.attr):
            continue
        problems.append(
            f"{path.relative_to(ROOT)}:{node.lineno}: {base.id}.{node.attr} "
            f"(module {target} has no attribute {node.attr!r})"
        )

if problems:
    print("MISSING ATTRIBUTES:")
    for item in sorted(set(problems)):
        print(" -", item)
    raise SystemExit(1)

print("All backend module attribute accesses resolve.")
