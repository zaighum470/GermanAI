"""Listening exercises: generation, TTS, grading and persistence."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import attempts_repo
from backend.services import activity_service, content_library
from backend.utils.scoring import grade_answer
from config import get_settings


def themes(level: str) -> list[str]:
    return content_library.listening_themes(level)


def generate(context: StudentContext, *, level: str, theme: str, count: int = 4) -> dict[str, Any]:
    from backend.ai.chains.listening import generate_listening

    exercise = generate_listening(
        get_settings(),
        level=level,
        theme=theme,
        count=count,
        language=context.explanation_language,
    )
    return exercise.model_dump()


def grade(
    context: StudentContext,
    *,
    level: str,
    exercise: dict[str, Any],
    answers: dict[int, str],
) -> dict[str, Any]:
    questions = list(exercise.get("questions") or [])
    graded: list[dict[str, Any]] = []
    correct = 0
    for index, question in enumerate(questions):
        given = str(answers.get(index, "") or "").strip()
        qtype = str(question.get("question_type", "multiple_choice"))
        is_correct, _ = grade_answer(qtype, str(question.get("correct_answer", "")), given)
        correct += 1 if is_correct else 0
        graded.append(
            {
                "prompt": question.get("prompt", ""),
                "answer": given,
                "correct_answer": question.get("correct_answer", ""),
                "is_correct": is_correct,
                "explanation": question.get("explanation", ""),
            }
        )
    score = round((correct / len(questions)) * 100, 2) if questions else 0.0
    snapshot = [
        {
            "prompt": question.get("prompt", ""),
            "options": question.get("options") or [],
            "correct_answer": question.get("correct_answer", ""),
            "explanation": question.get("explanation", ""),
            "question_type": question.get("question_type", "multiple_choice"),
        }
        for question in questions
    ]
    attempt = attempts_repo.add_listening_attempt(
        context.client,
        user_id=context.user_id,
        level_code=level,
        exercise_title=str(exercise.get("title", "Listening practice")),
        transcript=str(exercise.get("transcript", "")),
        questions=snapshot,
        answers=graded,
        score_percent=score,
    )
    activity_service.record(
        context.client, minutes=6, xp=12 + correct * 3
    )
    return {"score": score, "correct": correct, "total": len(questions), "graded": graded, "attempt": attempt}


def history(context: StudentContext, limit: int = 10) -> list[dict[str, Any]]:
    return attempts_repo.list_listening_attempts(context.client, context.user_id, limit=limit)
