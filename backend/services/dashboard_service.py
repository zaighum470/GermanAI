"""Dashboard aggregation — one place that assembles the learner's snapshot."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import profiles, progress, vocabulary_repo
from backend.services import curriculum_service


def _average(values: list[float]) -> float:
    return round(sum(values) / len(values), 1) if values else 0.0


def get_dashboard(context: StudentContext) -> dict[str, Any]:
    client = context.client
    level = context.effective_level
    tree = curriculum_service.level_tree(client, context.user_id, level)
    next_pair = curriculum_service.next_lesson(client, context.user_id, level)
    today = progress.today_activity(client, context.user_id)
    series = progress.activity_series(client, context.user_id, 7)
    vocab = vocabulary_repo.vocab_stats(client, context.user_id)
    quizzes = progress.completed_quizzes(client, context.user_id, limit=30)
    quiz_average = _average([float(q.get("score_percent", 0) or 0) for q in quizzes])
    streak = profiles.get_streak(client, context.user_id) or context.streak
    achievements = progress.list_achievements(client, context.user_id)
    daily_goal = int(context.preferences.get("daily_minutes", 15) or 15)
    minutes_today = int(today.get("minutes_spent", 0) or 0)

    return {
        "level": level,
        "level_label": _level_label(context),
        "tree": tree,
        "next": next_pair,
        "today": today,
        "series": series,
        "weekly_minutes": sum(int(item["minutes_spent"]) for item in series),
        "vocab": vocab,
        "quiz_average": quiz_average,
        "quiz_count": len(quizzes),
        "streak": streak,
        "achievements": achievements,
        "daily_goal": daily_goal,
        "minutes_today": minutes_today,
        "goal_percent": min(100, round((minutes_today / daily_goal) * 100)) if daily_goal else 0,
        "counts": progress.activity_counts(client, context.user_id),
    }


def _level_label(context: StudentContext) -> str:
    from backend.services.content_library import level_label

    return level_label(str(context.preferences.get("current_level_code", "absolute_beginner")))
