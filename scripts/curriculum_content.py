"""Single source of truth for the authored A1 and A2 curriculum.

The Python modules in ``scripts/seed_content`` are the authoring format. This
module validates them, exposes the curriculum to the SQL builder and exports
the reviewed JSON assets under ``curriculum/a1`` and ``curriculum/a2``.

Run from the project root:

    python scripts/curriculum_content.py

The export is deterministic: re-running it rewrites the JSON files in place.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
for path in (PROJECT_ROOT, SCRIPTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from seed_content.a1_part1 import A1_PART1_MODULES  # noqa: E402
from seed_content.a1_part2 import A1_PART2_MODULES  # noqa: E402
from seed_content.a2_part1 import A2_PART1_MODULES  # noqa: E402
from seed_content.a2_part2 import A2_PART2_MODULES  # noqa: E402
from seed_content.grammar_a1 import A1_GRAMMAR_TOPICS  # noqa: E402
from seed_content.grammar_a2 import A2_GRAMMAR_TOPICS  # noqa: E402
from seed_content.vocabulary_a1 import A1_VOCABULARY  # noqa: E402
from seed_content.vocabulary_a2 import A2_VOCABULARY  # noqa: E402

CURRICULUM_DIR = PROJECT_ROOT / "curriculum"
LEVELS = ("A1", "A2")

MODULES: dict[str, list[dict[str, Any]]] = {
    "A1": sorted(A1_PART1_MODULES + A1_PART2_MODULES, key=lambda item: int(item["module_number"])),
    "A2": sorted(A2_PART1_MODULES + A2_PART2_MODULES, key=lambda item: int(item["module_number"])),
}
VOCABULARY: dict[str, list[dict[str, Any]]] = {
    "A1": A1_VOCABULARY,
    "A2": A2_VOCABULARY,
}
GRAMMAR_TOPICS: dict[str, list[dict[str, Any]]] = {
    "A1": A1_GRAMMAR_TOPICS,
    "A2": A2_GRAMMAR_TOPICS,
}

_LESSON_TYPES = {"grammar", "vocabulary", "communication", "practice", "assessment"}
_REQUIRED_CONTENT_KEYS = {
    "objectives",
    "explanation",
    "structure",
    "rules",
    "examples",
    "common_mistakes",
    "exercises",
    "summary_en",
    "summary_ur",
}


def slugify(value: str) -> str:
    text = (
        value.lower()
        .replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def module_asset(module: dict[str, Any]) -> dict[str, Any]:
    """Return the reviewed JSON shape for one module."""
    lessons = []
    for index, lesson in enumerate(module["lessons"], start=1):
        item = dict(lesson)
        item["sort_order"] = index
        item["is_published"] = True
        lessons.append(item)
    minutes = sum(int(lesson.get("estimated_minutes", 10) or 10) for lesson in lessons)
    return {
        "level_code": module["level_code"],
        "module_number": int(module["module_number"]),
        "title": module["title"],
        "description": module["description"],
        "focus": module["focus"],
        "estimated_minutes": minutes,
        "sort_order": int(module.get("sort_order", module["module_number"])),
        "is_published": True,
        "lessons": lessons,
    }


def vocabulary_asset(level: str) -> dict[str, Any]:
    return {
        "level_code": level,
        "items": [dict(item) for item in VOCABULARY[level]],
    }


def grammar_asset(level: str) -> dict[str, Any]:
    return {
        "level_code": level,
        "topics": [dict(topic) for topic in GRAMMAR_TOPICS[level]],
    }


def modules_for(level: str) -> list[dict[str, Any]]:
    return [module_asset(module) for module in MODULES[level]]


def all_modules() -> list[dict[str, Any]]:
    return [item for level in LEVELS for item in modules_for(level)]


def module_filename(module: dict[str, Any]) -> str:
    return f"module_{int(module['module_number']):02d}_{slugify(str(module['title']))}.json"


def validate() -> list[str]:
    """Raise ValueError on content problems; return a short summary."""
    problems: list[str] = []
    seen_slugs: set[str] = set()
    for level in LEVELS:
        modules = MODULES[level]
        numbers = [int(module["module_number"]) for module in modules]
        if numbers != list(range(1, len(modules) + 1)):
            problems.append(f"{level}: module numbers must be 1..{len(modules)}, got {numbers}")
        for module in modules:
            if module["level_code"] != level:
                problems.append(f"{level}: module {module['module_number']} has wrong level")
            if not module["lessons"]:
                problems.append(f"{level} module {module['module_number']}: no lessons")
            for lesson in module["lessons"]:
                slug = str(lesson["slug"])
                if slug in seen_slugs:
                    problems.append(f"duplicate lesson slug: {slug}")
                seen_slugs.add(slug)
                if lesson["lesson_type"] not in _LESSON_TYPES:
                    problems.append(f"{slug}: invalid lesson_type {lesson['lesson_type']!r}")
                if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
                    problems.append(f"{slug}: lesson slug violates the database constraint")
                content = lesson.get("content") or {}
                missing = _REQUIRED_CONTENT_KEYS - set(content)
                if missing:
                    problems.append(f"{slug}: missing content keys {sorted(missing)}")
                explanation = content.get("explanation") or {}
                if not explanation.get("en") or not explanation.get("ur"):
                    problems.append(f"{slug}: explanation must include English and Urdu")
                if not content.get("rules") or not content.get("examples"):
                    problems.append(f"{slug}: at least one rule and one example are required")
                if not content.get("exercises"):
                    problems.append(f"{slug}: at least one exercise is required")

        vocabulary = VOCABULARY[level]
        words = set()
        for item in vocabulary:
            if item["level_code"] != level:
                problems.append(f"{level}: vocabulary item has wrong level: {item['german_word']}")
            key = (item["german_word"].lower(), item.get("article") or "")
            if key in words:
                problems.append(f"{level}: duplicate vocabulary item {item['german_word']}")
            words.add(key)
            if not item["english_meaning"] or not item["urdu_meaning"]:
                problems.append(f"{level}: vocabulary {item['german_word']} needs English and Urdu")
            if item["part_of_speech"] == "noun" and not item.get("article"):
                problems.append(f"{level}: noun {item['german_word']} needs an article")

        grammar = GRAMMAR_TOPICS[level]
        topic_slugs = {str(topic["slug"]) for topic in grammar}
        if len(topic_slugs) != len(grammar):
            problems.append(f"{level}: duplicate grammar topic slugs")
        for topic in grammar:
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(topic["slug"])):
                problems.append(f"{level}: invalid grammar slug {topic['slug']!r}")
            if not topic.get("key_points"):
                problems.append(f"{level}: grammar topic {topic['slug']} has no key points")
    if problems:
        raise ValueError("Curriculum validation failed:\n- " + "\n- ".join(problems))
    lesson_count = sum(len(module["lessons"]) for module in all_modules())
    word_count = sum(len(items) for items in VOCABULARY.values())
    topic_count = sum(len(items) for items in GRAMMAR_TOPICS.values())
    return [
        f"{len(all_modules())} modules",
        f"{lesson_count} lessons",
        f"{word_count} vocabulary items",
        f"{topic_count} grammar topics",
    ]


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_json_assets(directory: Path | None = None) -> list[Path]:
    """Write all reviewable JSON assets and return their paths."""
    base = directory or CURRICULUM_DIR
    written: list[Path] = []
    for level in LEVELS:
        folder = base / level.lower()
        folder.mkdir(parents=True, exist_ok=True)
        for stale in folder.glob("module_*.json"):
            stale.unlink()
        for module in modules_for(level):
            path = folder / module_filename(module)
            _write_json(path, module)
            written.append(path)
        path = folder / f"vocabulary_{level.lower()}.json"
        _write_json(path, vocabulary_asset(level))
        written.append(path)
        path = folder / f"grammar_{level.lower()}.json"
        _write_json(path, grammar_asset(level))
        written.append(path)
    return written


def main() -> int:
    summary = validate()
    paths = write_json_assets()
    print("Curriculum is valid: " + ", ".join(summary))
    print(f"Wrote {len(paths)} JSON files under {CURRICULUM_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
