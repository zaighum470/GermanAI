"""Progress analytics and the AI study-plan recommendation."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import profiles, progress, vocabulary_repo
from backend.services import curriculum_service


def overview(context: StudentContext) -> dict[str, Any]:
    client = context.client
    levels: dict[str, Any] = {}
    total_lessons = 0
    completed_lessons = 0
    for level in ("A1", "A2"):
        tree = curriculum_service.level_tree(client, context.user_id, level)
        levels[level] = {
            "total": tree["total_lessons"],
            "completed": tree["completed_lessons"],
            "percent": tree["completion_percent"],
        }
        total_lessons += tree["total_lessons"]
        completed_lessons += tree["completed_lessons"]

    quizzes = progress.completed_quizzes(client, context.user_id, limit=50)
    scores = [float(item.get("score_percent", 0) or 0) for item in quizzes]
    vocab = vocabulary_repo.vocab_stats(client, context.user_id)
    series = progress.activity_series(client, context.user_id, 14)
    weak = progress.weak_categories(client, context.user_id, limit=5)
    streak = profiles.get_streak(client, context.user_id) or context.streak

    return {
        "levels": levels,
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "overall_percent": round((completed_lessons / total_lessons) * 100) if total_lessons else 0,
        "quizzes": quizzes,
        "quiz_count": len(quizzes),
        "quiz_average": round(sum(scores) / len(scores), 1) if scores else 0.0,
        "best_quiz": round(max(scores), 1) if scores else 0.0,
        "vocab": vocab,
        "series": series,
        "total_minutes": sum(int(item["minutes_spent"]) for item in series),
        "weak_categories": weak,
        "achievements": progress.list_achievements(client, context.user_id),
        "recent_results": progress.recent_results(client, context.user_id, limit=8),
        "streak": streak,
        "counts": progress.activity_counts(client, context.user_id),
    }


def recent_activity_sentence(series: list[dict[str, Any]]) -> str:
    parts = []
    for item in series[-4:]:
        if int(item.get("minutes_spent", 0) or 0) > 0:
            parts.append(f"{item['date']}: {item['minutes_spent']} min, {item['xp']} XP")
    return "; ".join(parts) if parts else ""


def recommend(context: StudentContext, data: dict[str, Any]) -> dict[str, Any]:
    """Call the recommendation chain and return a serialisable study plan."""
    from backend.ai.chains.recommendation import build_study_plan
    from config import get_settings

    settings = get_settings()
    plan = build_study_plan(
        settings,
        level=context.effective_level,
        target=str(context.preferences.get("target_level_code", "A2")),
        daily_minutes=int(context.preferences.get("daily_minutes", 15) or 15),
        goal=str(context.preferences.get("learning_goal", "personal_development")),
        language=context.explanation_language,
        streak=int((data.get("streak") or {}).get("current_streak", 0) or 0),
        lessons_completed=int(data.get("completed_lessons", 0) or 0),
        vocab_due=int((data.get("vocab") or {}).get("due", 0) or 0),
        vocab_learned=int((data.get("vocab") or {}).get("learned", 0) or 0),
        quiz_average=float(data.get("quiz_average", 0) or 0),
        weak_topics=[str(item.get("topic")) for item in data.get("weak_categories", [])],
        recent_activity=recent_activity_sentence(data.get("series", [])),
    )
    return plan.model_dump()
