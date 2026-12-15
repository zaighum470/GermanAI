"""Grammar Academy: authored topics plus AI lesson generation."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.auth.guard import StudentContext
from backend.database.repositories import curriculum


def topics(client: Client, level_code: str) -> list[dict[str, Any]]:
    return curriculum.list_grammar_topics(client, level_code)


def topic_context(topic: dict[str, Any]) -> str:
    points = topic.get("key_points") or []
    if isinstance(points, list):
        joined = "; ".join(str(point) for point in points[:8])
    else:
        joined = str(points)
    return f"Authored topic summary: {topic.get('description', '')}. Key points: {joined}."


def explain(
    context: StudentContext,
    *,
    topic: str,
    level: str,
    authored_context: str = "",
) -> dict[str, Any]:
    from backend.ai.chains.grammar import explain_grammar
    from config import get_settings

    lesson = explain_grammar(
        get_settings(),
        topic=topic,
        level=level,
        language=context.explanation_language,
        context=authored_context,
    )
    return lesson.model_dump()
