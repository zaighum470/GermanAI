"""Quiz generation, deterministic grading and persistence."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import quizzes_repo
from backend.services import activity_service
from backend.utils.errors import ContentGenerationError
from backend.utils.logging import get_logger
from backend.utils.scoring import grade_answer, grade_to_cefr, score_attempt
from config import get_settings

logger = get_logger(__name__)

QUIZ_TYPES = [
    "grammar",
    "vocabulary",
    "sentence_formation",
    "translation",
    "fill_blank",
    "multiple_choice",
    "word_matching",
    "placement",
    "mock_exam",
]

OPEN_ENDED = {"short_answer", "translate"}


def generate(
    context: StudentContext,
    *,
    level: str,
    quiz_type: str,
    category: str,
    count: int = 5,
) -> dict[str, Any]:
    from backend.ai.chains.quiz import generate_quiz

    settings = get_settings()
    quiz = generate_quiz(
        settings,
        level=level,
        quiz_type=quiz_type,
        category=category,
        count=count,
        language=context.explanation_language,
    )
    if not quiz.questions:
        raise ContentGenerationError("The quiz had no questions.")
    attempt = quizzes_repo.create_attempt(
        context.client,
        user_id=context.user_id,
        level_code=level,
        quiz_type=quiz_type,
        category=category or "mixed",
        total_questions=len(quiz.questions),
    )
    questions = quizzes_repo.add_questions(
        context.client,
        context.user_id,
        str(attempt["id"]),
        [question.model_dump() for question in quiz.questions],
    )
    return {
        "attempt": attempt,
        "quiz": quiz.model_dump(),
        "questions": sorted(questions, key=lambda item: int(item.get("sort_order", 0))),
    }


def _ai_grade(
    context: StudentContext,
    *,
    level: str,
    question: dict[str, Any],
    answer: str,
) -> tuple[bool, float, str | None] | None:
    """Optional AI grading for open-ended questions; None means fall back."""
    if not get_settings().ai_configured:
        return None
    from backend.ai.chains.evaluation import evaluate_answer

    try:
        evaluation = evaluate_answer(
            get_settings(),
            level=level,
            question=str(question.get("prompt", "")),
            rubric=str(question.get("correct_answer", "")),
            answer=answer,
            points=int(question.get("points", 1) or 1),
            language=context.explanation_language,
        )
    except Exception as exc:  # noqa: BLE001 - deterministic grade is the fallback
        logger.info("AI answer evaluation unavailable: %s", type(exc).__name__)
        return None
    fraction = max(0.0, min(1.0, evaluation.score / 100))
    is_correct = evaluation.verdict != "incorrect"
    return is_correct, fraction, evaluation.feedback_en


def grade(
    context: StudentContext,
    *,
    attempt: dict[str, Any],
    questions: list[dict[str, Any]],
    answers: dict[str, str],
) -> dict[str, Any]:
    level = str(attempt.get("level_code") or context.effective_level)
    graded: list[dict[str, Any]] = []
    tuples: list[tuple[bool, float, int]] = []

    for question in questions:
        question_id = str(question["id"])
        answer = str(answers.get(question_id, "") or "").strip()
        qtype = str(question.get("question_type", ""))
        points = max(1, int(question.get("points", 1) or 1))
        feedback: str | None = None

        ai_result = None
        if answer and qtype in OPEN_ENDED:
            ai_result = _ai_grade(context, level=level, question=question, answer=answer)
        if ai_result is not None:
            is_correct, fraction, feedback = ai_result
        else:
            is_correct, fraction = grade_answer(
                qtype, str(question.get("correct_answer", "")), answer
            )
        earned = round(fraction * points, 2)
        tuples.append((is_correct, fraction, points))
        quizzes_repo.save_answer(
            context.client,
            user_id=context.user_id,
            question_id=question_id,
            attempt_id=str(attempt["id"]),
            answer_text=answer,
            is_correct=is_correct,
            points_earned=earned,
            ai_feedback=feedback,
        )
        graded.append(
            {
                "question": question,
                "answer": answer,
                "is_correct": is_correct,
                "fraction": fraction,
                "points_earned": earned,
                "points": points,
                "feedback": feedback,
            }
        )

    score = score_attempt(tuples)
    quizzes_repo.complete_attempt(
        context.client,
        user_id=context.user_id,
        attempt_id=str(attempt["id"]),
        total_questions=score.total_questions,
        correct_answers=score.correct_answers,
        score_percent=score.score_percent,
    )
    activity_service.record(
        context.client,
        minutes=max(4, score.total_questions * 2),
        xp=15 + score.correct_answers * 3,
        quizzes=1,
    )
    result: dict[str, Any] = {
        "score": score,
        "graded": graded,
        "quiz_type": attempt.get("quiz_type"),
        "level": level,
    }
    if attempt.get("quiz_type") == "placement":
        result["suggested_level"] = grade_to_cefr(score.score_percent)
    return result


def history(context: StudentContext, limit: int = 15) -> list[dict[str, Any]]:
    return quizzes_repo.list_attempts(context.client, context.user_id, limit=limit)
