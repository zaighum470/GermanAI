"""Curriculum browsing, lesson progress and completion."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.auth.guard import StudentContext
from backend.database.repositories import curriculum, progress
from backend.services import activity_service
from backend.utils.errors import NotFoundError


def level_tree(client: Client, user_id: str, level_code: str) -> dict[str, Any]:
    """Return modules with lessons, progress and completion percentages."""
    modules = curriculum.curriculum_tree(client, level_code)
    progress_rows = {str(row["lesson_id"]): row for row in progress.list_lesson_progress(client, user_id)}
    total_lessons = 0
    completed_lessons = 0
    for module in modules:
        module_completed = 0
        for lesson in module.get("lessons", []):
            row = progress_rows.get(str(lesson["id"]))
            lesson["progress"] = row
            lesson["completed"] = bool(row and row.get("status") == "completed")
            if lesson["completed"]:
                module_completed += 1
                completed_lessons += 1
        module["completed_lessons"] = module_completed
        module["lesson_count"] = len(module.get("lessons", []))
        module["completion_percent"] = (
            round((module_completed / module["lesson_count"]) * 100) if module["lesson_count"] else 0
        )
        total_lessons += module["lesson_count"]
    return {
        "level_code": level_code,
        "modules": modules,
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "completion_percent": round((completed_lessons / total_lessons) * 100) if total_lessons else 0,
    }


def next_lesson(client: Client, user_id: str, level_code: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    tree = level_tree(client, user_id, level_code)
    for module in tree["modules"]:
        for lesson in module["lessons"]:
            if not lesson["completed"]:
                return module, lesson
    if tree["modules"] and tree["modules"][0]["lessons"]:
        module = tree["modules"][0]
        return module, module["lessons"][0]
    return None


def lesson_detail(
    client: Client, user_id: str, lesson_id: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None]:
    lesson = curriculum.get_lesson(client, lesson_id)
    if not lesson:
        raise NotFoundError("Lesson not found.", user_message="That lesson is no longer available.")
    module = curriculum.get_module(client, str(lesson["module_id"]))
    if not module:
        raise NotFoundError("Module not found.")
    progress_row = progress.get_lesson_progress(client, user_id, lesson_id)
    return module, lesson, progress_row


def complete_lesson(
    context: StudentContext,
    *,
    lesson_id: str,
    score: int | None = None,
    time_spent_seconds: int = 0,
) -> dict[str, Any]:
    lesson = curriculum.get_lesson(context.client, lesson_id)
    if not lesson:
        raise NotFoundError("Lesson not found.")
    progress.upsert_lesson_progress(
        context.client,
        user_id=context.user_id,
        lesson_id=lesson_id,
        completion_percent=100,
        status="completed",
        score=score,
        time_spent_seconds=time_spent_seconds,
    )
    minutes = max(5, int(lesson.get("estimated_minutes", 10) or 10))
    streak = activity_service.record(
        context.client, minutes=minutes, xp=35, lessons=1
    )
    return {"streak": streak, "lesson": lesson}


def start_lesson(context: StudentContext, *, lesson_id: str) -> None:
    existing = progress.get_lesson_progress(context.client, context.user_id, lesson_id)
    if existing and existing.get("status") == "completed":
        return
    progress.upsert_lesson_progress(
        context.client,
        user_id=context.user_id,
        lesson_id=lesson_id,
        completion_percent=max(5, int(existing.get("completion_percent", 0) or 0)) if existing else 5,
        status="in_progress",
    )


def grammar_topics(client: Client, level_code: str) -> list[dict[str, Any]]:
    return curriculum.list_grammar_topics(client, level_code)
