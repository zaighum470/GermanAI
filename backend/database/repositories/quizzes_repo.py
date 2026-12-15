"""Quiz attempts, generated questions and student answers."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.database.repositories.common import execute, execute_one, now_iso


def create_attempt(
    client: Client,
    *,
    user_id: str,
    level_code: str,
    quiz_type: str,
    category: str | None,
    total_questions: int,
) -> dict[str, Any]:
    data = execute(
        client.table("quiz_attempts").insert(
            {
                "user_id": user_id,
                "level_code": level_code,
                "quiz_type": quiz_type,
                "category": category,
                "total_questions": total_questions,
                "status": "in_progress",
            }
        )
    )
    if not data:
        raise RuntimeError("Quiz attempt could not be created.")
    return data[0]


def get_attempt(client: Client, user_id: str, attempt_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("quiz_attempts")
        .select("*")
        .eq("id", attempt_id)
        .eq("user_id", user_id)
        .limit(1)
    )


def list_attempts(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("quiz_attempts")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(limit)
    )


def add_questions(client: Client, user_id: str, attempt_id: str, questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    payload = []
    for index, question in enumerate(questions, start=1):
        payload.append(
            {
                "attempt_id": attempt_id,
                "user_id": user_id,
                "question_type": question["question_type"],
                "prompt": question["prompt"],
                "options": question.get("options") or [],
                "correct_answer": question["correct_answer"],
                "explanation": question.get("explanation") or "",
                "points": max(1, min(10, int(question.get("points") or 1))),
                "sort_order": index,
            }
        )
    if not payload:
        return []
    return execute(client.table("quiz_questions").insert(payload))


def list_questions(client: Client, user_id: str, attempt_id: str) -> list[dict[str, Any]]:
    data = execute(
        client.table("quiz_questions")
        .select("*")
        .eq("attempt_id", attempt_id)
        .eq("user_id", user_id)
        .order("sort_order")
    )
    return sorted(data, key=lambda item: int(item.get("sort_order", 0)))


def save_answer(
    client: Client,
    *,
    user_id: str,
    question_id: str,
    attempt_id: str,
    answer_text: str,
    is_correct: bool,
    points_earned: float,
    ai_feedback: str | None = None,
) -> dict[str, Any] | None:
    data = execute(
        client.table("quiz_answers").upsert(
            {
                "question_id": question_id,
                "attempt_id": attempt_id,
                "user_id": user_id,
                "answer_text": answer_text[:4000],
                "is_correct": bool(is_correct),
                "points_earned": round(max(0.0, float(points_earned)), 2),
                "ai_feedback": ai_feedback,
                "answered_at": now_iso(),
            },
            on_conflict="question_id",
        )
    )
    return data[0] if data else None


def list_answers(client: Client, user_id: str, attempt_id: str) -> list[dict[str, Any]]:
    return execute(
        client.table("quiz_answers")
        .select("*")
        .eq("attempt_id", attempt_id)
        .eq("user_id", user_id)
    )


def complete_attempt(
    client: Client,
    *,
    user_id: str,
    attempt_id: str,
    total_questions: int,
    correct_answers: int,
    score_percent: float,
) -> dict[str, Any] | None:
    data = execute(
        client.table("quiz_attempts")
        .update(
            {
                "total_questions": total_questions,
                "correct_answers": correct_answers,
                "score_percent": round(max(0.0, min(100.0, score_percent)), 2),
                "status": "completed",
                "completed_at": now_iso(),
            }
        )
        .eq("id", attempt_id)
        .eq("user_id", user_id)
    )
    return data[0] if data else None


def abandon_attempt(client: Client, user_id: str, attempt_id: str) -> None:
    execute(
        client.table("quiz_attempts")
        .update({"status": "abandoned"})
        .eq("id", attempt_id)
        .eq("user_id", user_id)
    )
