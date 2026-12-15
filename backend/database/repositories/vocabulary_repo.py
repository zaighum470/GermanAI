"""Per-student vocabulary state and SM-2 review log."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from supabase import Client

from backend.database.repositories.common import count, execute, execute_one, now_iso

STUDENT_WORD_SELECT = "*, vocabulary(*)"


def list_student_words(
    client: Client,
    user_id: str,
    *,
    status: str | None = None,
    favorites_only: bool = False,
    limit: int = 300,
) -> list[dict[str, Any]]:
    query = (
        client.table("student_vocabulary")
        .select(STUDENT_WORD_SELECT)
        .eq("user_id", user_id)
    )
    if status:
        query = query.eq("status", status)
    if favorites_only:
        query = query.eq("is_favorite", True)
    return execute(query.order("created_at", desc=True).limit(limit))


def get_student_word(client: Client, user_id: str, vocabulary_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("student_vocabulary")
        .select(STUDENT_WORD_SELECT)
        .eq("user_id", user_id)
        .eq("vocabulary_id", vocabulary_id)
        .limit(1)
    )


def add_word(client: Client, user_id: str, vocabulary_id: str) -> dict[str, Any] | None:
    data = execute(
        client.table("student_vocabulary").upsert(
            {
                "user_id": user_id,
                "vocabulary_id": vocabulary_id,
                "due_at": now_iso(),
            },
            on_conflict="user_id,vocabulary_id",
            ignore_duplicates=True,
        )
    )
    return data[0] if data else get_student_word(client, user_id, vocabulary_id)


def update_word(
    client: Client,
    user_id: str,
    student_word_id: str,
    **fields: Any,
) -> dict[str, Any] | None:
    allowed = {"status", "is_favorite", "ease_factor", "interval_days", "repetitions", "lapses", "due_at", "last_reviewed_at"}
    payload = {key: value for key, value in fields.items() if key in allowed}
    if not payload:
        return None
    data = execute(
        client.table("student_vocabulary")
        .update(payload)
        .eq("id", student_word_id)
        .eq("user_id", user_id)
    )
    return data[0] if data else None


def remove_word(client: Client, user_id: str, student_word_id: str) -> None:
    execute(
        client.table("student_vocabulary")
        .delete()
        .eq("id", student_word_id)
        .eq("user_id", user_id)
    )


def due_words(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("student_vocabulary")
        .select(STUDENT_WORD_SELECT)
        .eq("user_id", user_id)
        .lte("due_at", datetime.now(timezone.utc).isoformat())
        .order("due_at")
        .limit(limit)
    )


def count_due(client: Client, user_id: str) -> int:
    return count(
        client.table("student_vocabulary")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .lte("due_at", datetime.now(timezone.utc).isoformat())
    )


def vocab_stats(client: Client, user_id: str) -> dict[str, int]:
    words = execute(
        client.table("student_vocabulary")
        .select("status,is_favorite")
        .eq("user_id", user_id)
        .limit(1000)
    )
    return {
        "total": len(words),
        "learning": sum(1 for word in words if word.get("status") == "learning"),
        "learned": sum(1 for word in words if word.get("status") == "learned"),
        "favorites": sum(1 for word in words if word.get("is_favorite")),
        "due": count_due(client, user_id),
    }


def insert_review(
    client: Client,
    *,
    user_id: str,
    student_vocabulary_id: str,
    quality: int,
    previous_interval_days: int,
    interval_days_after: int,
    ease_factor_after: float,
) -> dict[str, Any] | None:
    data = execute(
        client.table("vocabulary_reviews").insert(
            {
                "user_id": user_id,
                "student_vocabulary_id": student_vocabulary_id,
                "quality": quality,
                "previous_interval_days": previous_interval_days,
                "interval_days_after": interval_days_after,
                "ease_factor_after": ease_factor_after,
            }
        )
    )
    return data[0] if data else None


def review_history(client: Client, user_id: str, limit: int = 30) -> list[dict[str, Any]]:
    return execute(
        client.table("vocabulary_reviews")
        .select("*")
        .eq("user_id", user_id)
        .order("reviewed_at", desc=True)
        .limit(limit)
    )
