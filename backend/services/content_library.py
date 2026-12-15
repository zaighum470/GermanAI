"""Runtime curriculum library: scenarios, prompts, tasks and themes.

These small JSON assets are versioned with the code and read directly by the
app. They are not learner data and do not require database access.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.utils.logging import get_logger

logger = get_logger(__name__)
LIBRARY_DIR = Path(__file__).resolve().parents[2] / "curriculum"
LEVEL_LABELS = {"absolute_beginner": "Absolute beginner", "A1": "A1 - Beginner", "A2": "A2 - Elementary"}


@lru_cache(maxsize=16)
def _load(name: str) -> dict[str, Any]:
    path = LIBRARY_DIR / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("Curriculum asset %s unavailable: %s", name, type(exc).__name__)
        return {}


def level_label(code: str) -> str:
    return LEVEL_LABELS.get(code, code)


def _items(name: str, level: str) -> list[dict[str, Any]]:
    data = _load(name)
    if isinstance(data, dict):
        return list(data.get(level, []) or [])
    return []


def conversation_scenarios(level: str) -> list[dict[str, Any]]:
    return _items("scenarios.json", level)


def speaking_prompts(level: str) -> list[dict[str, Any]]:
    return _items("speaking_prompts.json", level)


def writing_tasks(level: str) -> list[dict[str, Any]]:
    return _items("writing_tasks.json", level)


def reading_themes(level: str) -> list[str]:
    data = _load("themes.json")
    return list(((data.get(level) or {}).get("reading")) or [])


def listening_themes(level: str) -> list[str]:
    data = _load("themes.json")
    return list(((data.get(level) or {}).get("listening")) or [])


def scenario_by_slug(level: str, slug: str) -> dict[str, Any] | None:
    return next((item for item in conversation_scenarios(level) if item.get("slug") == slug), None)


def clear_cache() -> None:
    _load.cache_clear()
