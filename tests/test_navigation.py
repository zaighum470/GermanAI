"""Navigation and widget-ownership guards.

Two bugs in this area were invisible to unit tests but fatal at runtime:

* A ``pages/`` directory turns on Streamlit's automatic multipage sidebar, which
  renders and links to every screen *before* ``app.py``'s auth gate runs.
* Rendering the same widget key twice in one run (sidebar + page) raises
  ``StreamlitDuplicateElementKey`` and replaces the whole screen with an error.

These tests keep the layout honest without needing a browser.
"""

from __future__ import annotations

import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
VIEWS = ROOT / "views"


def _python_files(directory: pathlib.Path) -> list[pathlib.Path]:
    return [
        path
        for path in directory.rglob("*.py")
        if "__pycache__" not in path.parts
    ]


def test_pages_directory_is_absent() -> None:
    """A ``pages/`` folder would bypass the auth gate with an automatic sidebar."""
    assert not (ROOT / "pages").exists(), (
        "Move screens to views/: a pages/ folder enables Streamlit's automatic "
        "multipage navigation, which renders links before authentication."
    )


def test_every_page_spec_has_a_renderable_view() -> None:
    from backend.ui.navigation import PAGE_SPECS

    assert len(PAGE_SPECS) == 15
    assert len({spec.key for spec in PAGE_SPECS}) == len(PAGE_SPECS)
    assert len({spec.module for spec in PAGE_SPECS}) == len(PAGE_SPECS)
    assert len({spec.key.replace("_", "-") for spec in PAGE_SPECS}) == len(PAGE_SPECS)

    missing: list[str] = []
    for spec in PAGE_SPECS:
        module_path = VIEWS / f"{spec.module}.py"
        if not module_path.is_file():
            missing.append(f"{spec.key}: views/{spec.module}.py is missing")
            continue
        tree = ast.parse(module_path.read_text(encoding="utf-8"), filename=str(module_path))
        if not any(
            isinstance(node, ast.FunctionDef) and node.name == "render" for node in tree.body
        ):
            missing.append(f"{spec.key}: views/{spec.module}.py has no render()")
    assert not missing, "Broken page specs:\n" + "\n".join(missing)


def test_level_selector_is_owned_by_the_sidebar() -> None:
    """Only ``app.py`` may create the level widget.

    Pages call ``components.active_level`` (a session-state read). Calling
    ``level_selector`` from a page *and* the sidebar raises a duplicate-key
    error on every render.
    """
    offenders: list[str] = []
    for path in _python_files(VIEWS):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "level_selector":
                    offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert not offenders, (
        "Pages must call components.active_level(context); the sidebar owns the "
        "single level_selector widget:\n" + "\n".join(sorted(offenders))
    )


def test_entrypoint_renders_the_selector_once() -> None:
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"), filename="app.py")
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "level_selector"
    ]
    assert len(calls) == 1, "app.py must render exactly one level_selector widget"
