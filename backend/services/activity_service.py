"""Record study activity and refresh achievements atomically."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.database.repositories import progress
from backend.utils.logging import get_logger

logger = get_logger(__name__)


def record(
    client: Client,
    *,
    minutes: int = 0,
    xp: int = 0,
    lessons: int = 0,
    quizzes: int = 0,
    vocabulary: int = 0,
) -> dict[str, Any]:
    """Record activity and return the updated streak.

    This is intentionally best-effort: the primary user action (lesson saved,
    quiz graded, message stored, etc.) has already succeeded before this runs.
    If the activity/streak RPC fails (e.g. migration not yet applied), we log a
    warning and return an empty dict so the user keeps their result.
    """
    try:
        streak = progress.record_study_activity(
            client,
            minutes=minutes,
            xp=xp,
            lessons=lessons,
            quizzes=quizzes,
            vocabulary=vocabulary,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Activity not recorded (primary action still saved): %s", exc)
        return {}

    try:
        progress.refresh_achievements(client)
    except Exception as exc:  # noqa: BLE001
        logger.info("Achievement refresh skipped: %s", type(exc).__name__)
    return streak
