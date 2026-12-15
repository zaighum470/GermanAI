"""Writing practice: AI evaluation, persistence and history."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import attempts_repo
from backend.services import activity_service, content_library
from backend.utils.validation import count_words, validate_german_text
from config import get_settings


def tasks(level: str) -> list[dict[str, Any]]:
    return content_library.writing_tasks(level)


def evaluate(
    context: StudentContext,
    *,
    level: str,
    task_type: str,
    task_prompt: str,
    text: str,
    min_words: int = 20,
) -> dict[str, Any]:
    from backend.ai.chains.writing import evaluate_writing

    settings = get_settings()
    clean = validate_german_text(
        text,
        max_length=settings.max_writing_characters,
        min_words=min_words,
        field="writing",
    )
    evaluation = evaluate_writing(
        settings,
        level=level,
        text=clean,
        task_type=task_type,
        task_prompt=task_prompt,
        language=context.explanation_language,
    )
    submission = attempts_repo.add_writing_submission(
        context.client,
        user_id=context.user_id,
        level_code=level,
        task_type=task_type,
        prompt=task_prompt,
        content=clean,
        word_count=count_words(clean),
        ai_feedback=evaluation.model_dump(),
        estimated_cefr_level=(
            evaluation.cefr_estimate if evaluation.cefr_estimate in {"A1", "A2"} else None
        ),
        score=evaluation.score,
        status="evaluated",
    )
    activity_service.record(context.client, minutes=6, xp=20)
    return {"evaluation": evaluation.model_dump(), "submission": submission}


def history(context: StudentContext, limit: int = 15) -> list[dict[str, Any]]:
    return attempts_repo.list_writing_submissions(context.client, context.user_id, limit=limit)
