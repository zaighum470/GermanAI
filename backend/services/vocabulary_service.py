"""Vocabulary browsing, SM-2 reviews and AI vocabulary enrichment."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import curriculum, vocabulary_repo
from backend.services import activity_service
from backend.utils.errors import NotFoundError
from backend.utils.sm2 import ReviewState, schedule


def browse(
    context: StudentContext,
    *,
    level_code: str,
    search: str = "",
    category: str | None = None,
) -> list[dict[str, Any]]:
    words = curriculum.list_vocabulary(
        context.client, level_code=level_code, category=category, search=search
    )
    saved = {
        str(item["vocabulary_id"]): item
        for item in vocabulary_repo.list_student_words(context.client, context.user_id)
    }
    for word in words:
        word["student_state"] = saved.get(str(word["id"]))
    return words


def categories(context: StudentContext, level_code: str) -> list[str]:
    return curriculum.vocabulary_categories(context.client, level_code)


def my_words(
    context: StudentContext, *, favorites_only: bool = False
) -> list[dict[str, Any]]:
    return vocabulary_repo.list_student_words(
        context.client, context.user_id, favorites_only=favorites_only
    )


def add_word(context: StudentContext, vocabulary_id: str) -> dict[str, Any]:
    word = curriculum.get_vocabulary(context.client, vocabulary_id)
    if not word:
        raise NotFoundError("Vocabulary item not found.")
    existing = vocabulary_repo.get_student_word(
        context.client, context.user_id, vocabulary_id
    )
    if existing:
        return existing
    saved = vocabulary_repo.add_word(context.client, context.user_id, vocabulary_id)
    activity_service.record(context.client, minutes=1, xp=5)
    if not saved:
        raise NotFoundError("The word could not be added.", user_message="That word could not be saved.")
    return saved


def toggle_favorite(context: StudentContext, student_word: dict[str, Any]) -> dict[str, Any] | None:
    return vocabulary_repo.update_word(
        context.client,
        context.user_id,
        str(student_word["id"]),
        is_favorite=not bool(student_word.get("is_favorite")),
    )


def remove_word(context: StudentContext, student_word_id: str) -> None:
    vocabulary_repo.remove_word(context.client, context.user_id, student_word_id)


def review_queue(context: StudentContext, limit: int = 20) -> list[dict[str, Any]]:
    return vocabulary_repo.due_words(context.client, context.user_id, limit=limit)


def review(
    context: StudentContext,
    student_word: dict[str, Any],
    quality: int,
) -> dict[str, Any]:
    """Apply one SM-2 grade, persist the log and return the next schedule."""
    state = ReviewState(
        ease_factor=float(student_word.get("ease_factor", 2.5) or 2.5),
        interval_days=int(student_word.get("interval_days", 0) or 0),
        repetitions=int(student_word.get("repetitions", 0) or 0),
        lapses=int(student_word.get("lapses", 0) or 0),
    )
    outcome = schedule(state, quality)
    vocabulary_repo.update_word(
        context.client,
        context.user_id,
        str(student_word["id"]),
        ease_factor=outcome.state.ease_factor,
        interval_days=outcome.state.interval_days,
        repetitions=outcome.state.repetitions,
        lapses=outcome.state.lapses,
        due_at=outcome.due_at.isoformat(),
        status=outcome.status,
        last_reviewed_at=outcome.due_at.isoformat(),
    )
    vocabulary_repo.insert_review(
        context.client,
        user_id=context.user_id,
        student_vocabulary_id=str(student_word["id"]),
        quality=outcome.quality,
        previous_interval_days=state.interval_days,
        interval_days_after=outcome.state.interval_days,
        ease_factor_after=outcome.state.ease_factor,
    )
    activity_service.record(
        context.client, minutes=1, xp=4 if outcome.quality >= 3 else 2, vocabulary=1
    )
    return {
        "outcome": outcome,
        "word": (student_word.get("vocabulary") or {}),
    }


def stats(context: StudentContext) -> dict[str, int]:
    return vocabulary_repo.vocab_stats(context.client, context.user_id)


def generate_extra_words(
    context: StudentContext,
    *,
    level: str,
    category: str,
    count: int = 8,
) -> dict[str, Any]:
    from backend.ai.chains.vocabulary import generate_vocabulary
    from config import get_settings

    result = generate_vocabulary(
        get_settings(),
        level=level,
        category=category,
        count=count,
        language=context.explanation_language,
        context="The student wants extra practice words for self-study.",
    )
    return result.model_dump()
