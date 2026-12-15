"""Read-only curriculum access (RLS allows published rows only)."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.database.repositories.common import count, execute, execute_one

LEVEL_ORDER = {"absolute_beginner": 0, "A1": 1, "A2": 2}


def list_levels(client: Client) -> list[dict[str, Any]]:
    data = execute(client.table("cefr_levels").select("*").eq("is_active", True).order("sort_order"))
    return sorted(data, key=lambda item: int(item.get("sort_order", 0)))


def list_modules(client: Client, level_code: str) -> list[dict[str, Any]]:
    return execute(
        client.table("modules")
        .select("*")
        .eq("level_code", level_code)
        .eq("is_published", True)
        .order("sort_order")
    )


def get_module(client: Client, module_id: str) -> dict[str, Any] | None:
    return execute_one(client.table("modules").select("*").eq("id", module_id).limit(1))


def list_lessons(client: Client, module_id: str) -> list[dict[str, Any]]:
    data = execute(
        client.table("lessons")
        .select("*")
        .eq("module_id", module_id)
        .eq("is_published", True)
        .order("sort_order")
    )
    return sorted(data, key=lambda item: int(item.get("sort_order", 0)))


def get_lesson(client: Client, lesson_id: str) -> dict[str, Any] | None:
    return execute_one(client.table("lessons").select("*").eq("id", lesson_id).limit(1))


def find_lesson(client: Client, slug: str, module_id: str | None = None) -> dict[str, Any] | None:
    query = client.table("lessons").select("*").eq("slug", slug).eq("is_published", True)
    if module_id:
        query = query.eq("module_id", module_id)
    return execute_one(query.limit(1))


def lessons_for_level(client: Client, level_code: str) -> list[dict[str, Any]]:
    """All published lessons for a level, ordered by module then lesson."""
    modules = list_modules(client, level_code)
    lessons: list[dict[str, Any]] = []
    for module in modules:
        for lesson in list_lessons(client, module["id"]):
            lesson = dict(lesson)
            lesson["_module"] = module
            lessons.append(lesson)
    return lessons


def curriculum_tree(client: Client, level_code: str) -> list[dict[str, Any]]:
    """Modules with their lessons embedded (one query per module)."""
    modules = list_modules(client, level_code)
    for module in modules:
        module["lessons"] = list_lessons(client, module["id"])
    return modules


def count_lessons(client: Client, level_code: str) -> int:
    modules = list_modules(client, level_code)
    total = 0
    for module in modules:
        total += count(
            client.table("lessons")
            .select("id", count="exact")
            .eq("module_id", module["id"])
            .eq("is_published", True)
        )
    return total


def list_grammar_topics(client: Client, level_code: str) -> list[dict[str, Any]]:
    data = execute(
        client.table("grammar_topics")
        .select("*")
        .eq("level_code", level_code)
        .eq("is_published", True)
        .order("sort_order")
    )
    return sorted(data, key=lambda item: int(item.get("sort_order", 0)))


def get_grammar_topic(client: Client, topic_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("grammar_topics").select("*").eq("id", topic_id).limit(1)
    )


def list_vocabulary(
    client: Client,
    *,
    level_code: str | None = None,
    category: str | None = None,
    search: str | None = None,
    limit: int = 300,
) -> list[dict[str, Any]]:
    query = client.table("vocabulary").select("*").eq("is_published", True)
    if level_code:
        query = query.eq("level_code", level_code)
    if category:
        query = query.eq("category", category)
    if search:
        term = search.strip().replace(",", " ").replace("%", "")
        if term:
            query = query.or_(
                f"german_word.ilike.%{term}%,english_meaning.ilike.%{term}%,urdu_meaning.ilike.%{term}%"
            )
    data = execute(query.order("category").order("german_word").limit(limit))
    return data


def vocabulary_categories(client: Client, level_code: str) -> list[str]:
    data = execute(
        client.table("vocabulary")
        .select("category")
        .eq("level_code", level_code)
        .eq("is_published", True)
    )
    return sorted({str(item.get("category", "")) for item in data if item.get("category")})


def get_vocabulary(client: Client, vocabulary_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("vocabulary").select("*").eq("id", vocabulary_id).limit(1)
    )


def count_vocabulary(client: Client, level_code: str) -> int:
    return count(
        client.table("vocabulary")
        .select("id", count="exact")
        .eq("level_code", level_code)
        .eq("is_published", True)
    )
