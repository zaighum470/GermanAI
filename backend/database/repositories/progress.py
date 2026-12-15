"""Learning progress, activity, streaks and achievements."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from supabase import Client

from backend.database.repositories.common import count, execute, execute_one, now_iso, rows
from backend.utils.errors import DatabaseError
from backend.utils.logging import get_logger

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Lesson progress
# --------------------------------------------------------------------------- #
def list_lesson_progress(client: Client, user_id: str) -> list[dict[str, Any]]:
    return execute(
        client.table("lesson_progress")
        .select("*")
        .eq("user_id", user_id)
        .order("updated_at", desc=True)
    )


def get_lesson_progress(client: Client, user_id: str, lesson_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("lesson_progress")
        .select("*")
        .eq("user_id", user_id)
        .eq("lesson_id", lesson_id)
        .limit(1)
    )


def upsert_lesson_progress(
    client: Client,
    *,
    user_id: str,
    lesson_id: str,
    completion_percent: int,
    status: str,
    score: int | None = None,
    time_spent_seconds: int = 0,
) -> dict[str, Any] | None:
    payload = {
        "user_id": user_id,
        "lesson_id": lesson_id,
        "completion_percent": max(0, min(100, int(completion_percent))),
        "status": status,
        "score": score,
        "time_spent_seconds": max(0, int(time_spent_seconds)),
        "last_accessed_at": now_iso(),
        "completed_at": now_iso() if status == "completed" else None,
    }
    data = execute(
        client.table("lesson_progress").upsert(payload, on_conflict="user_id,lesson_id")
    )
    return data[0] if data else None


def completed_lesson_ids(client: Client, user_id: str) -> set[str]:
    data = execute(
        client.table("lesson_progress")
        .select("lesson_id")
        .eq("user_id", user_id)
        .eq("status", "completed")
    )
    return {str(item["lesson_id"]) for item in data if item.get("lesson_id")}


def completed_lesson_count(client: Client, user_id: str) -> int:
    return count(
        client.table("lesson_progress")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("status", "completed")
    )


# --------------------------------------------------------------------------- #
# Activity + streak (atomic RPC defined in migration 0003)
# --------------------------------------------------------------------------- #
def record_study_activity(
    client: Client,
    *,
    minutes: int = 0,
    xp: int = 0,
    lessons: int = 0,
    quizzes: int = 0,
    vocabulary: int = 0,
    activity_date: date | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "p_minutes": max(0, int(minutes)),
        "p_xp": max(0, int(xp)),
        "p_lessons": max(0, int(lessons)),
        "p_quizzes": max(0, int(quizzes)),
        "p_vocabulary": max(0, int(vocabulary)),
    }
    if activity_date is not None:
        params["p_activity_date"] = activity_date.isoformat()
    try:
        response = client.rpc("record_study_activity", params).execute()
    except Exception as exc:  # noqa: BLE001
        code = str(getattr(exc, "code", "") or "")
        logger.warning(
            "record_study_activity failed: %s code=%s", type(exc).__name__, code or "-"
        )
        raise DatabaseError(
            "Could not record your activity.",
            user_message=(
                "We could not save this activity. Your other work is safe — "
                "please try again in a moment."
            ),
            details={"rpc": "record_study_activity", "code": code},
        ) from exc
    data = rows(response)
    return data[0] if data else {}


def refresh_achievements(client: Client) -> list[dict[str, Any]]:
    """Award any newly earned badges and return the current badge list."""
    try:
        client.rpc("refresh_achievements", {}).execute()
    except Exception as exc:  # noqa: BLE001 - badges must never break a lesson
        logger.info("refresh_achievements skipped: %s", type(exc).__name__)
        return []
    return list_achievements(client)


def list_achievements(client: Client, user_id: str | None = None) -> list[dict[str, Any]]:
    query = client.table("achievements").select("*")
    if user_id:
        query = query.eq("user_id", user_id)
    return execute(query.order("earned_at", desc=True))


def activity_series(client: Client, user_id: str, days: int = 14) -> list[dict[str, Any]]:
    start = (date.today() - timedelta(days=days - 1)).isoformat()
    data = execute(
        client.table("daily_activity")
        .select("*")
        .eq("user_id", user_id)
        .gte("activity_date", start)
        .order("activity_date")
    )
    by_date = {str(item.get("activity_date")): item for item in data}
    series: list[dict[str, Any]] = []
    for offset in range(days - 1, -1, -1):
        day = (date.today() - timedelta(days=offset)).isoformat()
        item = by_date.get(day, {})
        series.append(
            {
                "date": day,
                "minutes_spent": int(item.get("minutes_spent", 0) or 0),
                "xp": int(item.get("xp", 0) or 0),
                "lessons_completed": int(item.get("lessons_completed", 0) or 0),
                "quizzes_completed": int(item.get("quizzes_completed", 0) or 0),
                "vocabulary_reviewed": int(item.get("vocabulary_reviewed", 0) or 0),
            }
        )
    return series


def today_activity(client: Client, user_id: str) -> dict[str, Any]:
    today = date.today().isoformat()
    return execute_one(
        client.table("daily_activity")
        .select("*")
        .eq("user_id", user_id)
        .eq("activity_date", today)
        .limit(1)
    ) or {"minutes_spent": 0, "xp": 0}


def total_minutes(client: Client, user_id: str) -> int:
    data = execute(
        client.table("daily_activity").select("minutes_spent").eq("user_id", user_id)
    )
    return sum(int(item.get("minutes_spent", 0) or 0) for item in data)


# --------------------------------------------------------------------------- #
# Cross-feature stats
# --------------------------------------------------------------------------- #
def _count(client: Client, table: str, user_id: str, **filters: Any) -> int:
    query = client.table(table).select("id", count="exact").eq("user_id", user_id)
    for key, value in filters.items():
        query = query.eq(key, value)
    return count(query)


def activity_counts(client: Client, user_id: str) -> dict[str, int]:
    return {
        "quizzes": _count(client, "quiz_attempts", user_id, status="completed"),
        "writing": _count(client, "writing_submissions", user_id),
        "speaking": _count(client, "speaking_attempts", user_id),
        "reading": _count(client, "reading_attempts", user_id),
        "listening": _count(client, "listening_attempts", user_id),
        "conversations": _count(client, "conversations", user_id),
    }


def completed_quizzes(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("quiz_attempts")
        .select("*")
        .eq("user_id", user_id)
        .eq("status", "completed")
        .order("completed_at", desc=True)
        .limit(limit)
    )


def weak_categories(client: Client, user_id: str, limit: int = 4) -> list[dict[str, Any]]:
    """Aggregate completed quiz scores by category to surface weak areas."""
    data = execute(
        client.table("quiz_attempts")
        .select("category,score_percent,quiz_type")
        .eq("user_id", user_id)
        .eq("status", "completed")
        .limit(100)
    )
    buckets: dict[str, list[float]] = {}
    for item in data:
        label = str(item.get("category") or item.get("quiz_type") or "general").replace("_", " ").title()
        buckets.setdefault(label, []).append(float(item.get("score_percent", 0) or 0))
    summary = [
        {"topic": label, "average": round(sum(values) / len(values), 1), "attempts": len(values)}
        for label, values in buckets.items()
    ]
    return sorted(summary, key=lambda item: item["average"])[:limit]


def recent_results(client: Client, user_id: str, limit: int = 8) -> list[dict[str, Any]]:
    """Merge recent quiz/writing/reading/listening results into one timeline."""
    results: list[dict[str, Any]] = []
    for table, label, score_field in (
        ("quiz_attempts", "Quiz", "score_percent"),
        ("writing_submissions", "Writing", "score"),
        ("reading_attempts", "Reading", "score_percent"),
        ("listening_attempts", "Listening", "score_percent"),
    ):
        query = client.table(table).select(f"id,created_at,{score_field}").eq("user_id", user_id)
        if table == "quiz_attempts":
            query = query.eq("status", "completed")
        for item in execute(query.order("created_at", desc=True).limit(limit)):
            results.append(
                {
                    "label": label,
                    "score": item.get(score_field),
                    "created_at": item.get("created_at"),
                }
            )
    results.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
    return results[:limit]
