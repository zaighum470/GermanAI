"""Writing, speaking, reading and listening attempt persistence."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.database.repositories.common import execute, execute_one, now_iso


# --------------------------------------------------------------------------- #
# Writing
# --------------------------------------------------------------------------- #
def add_writing_submission(
    client: Client,
    *,
    user_id: str,
    level_code: str,
    task_type: str,
    prompt: str,
    content: str,
    word_count: int,
    ai_feedback: dict[str, Any],
    estimated_cefr_level: str | None,
    score: int | None,
    status: str = "evaluated",
) -> dict[str, Any]:
    data = execute(
        client.table("writing_submissions").insert(
            {
                "user_id": user_id,
                "level_code": level_code,
                "task_type": task_type,
                "prompt": prompt[:2000],
                "content": content,
                "word_count": word_count,
                "ai_feedback": ai_feedback,
                "estimated_cefr_level": estimated_cefr_level,
                "score": score,
                "status": status,
            }
        )
    )
    if not data:
        raise RuntimeError("Writing submission could not be stored.")
    return data[0]


def list_writing_submissions(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("writing_submissions")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(limit)
    )


# --------------------------------------------------------------------------- #
# Speaking
# --------------------------------------------------------------------------- #
def add_speaking_attempt(
    client: Client,
    *,
    user_id: str,
    level_code: str,
    exercise_type: str,
    prompt_text: str,
    expected_text: str,
    audio_duration_seconds: float | None,
    transcript: str,
    stt_provider: str,
    grammar_feedback: dict[str, Any],
    pronunciation_score: float | None,
    pronunciation_provider: str | None,
    pronunciation_details: dict[str, Any],
    score: int | None,
) -> dict[str, Any]:
    data = execute(
        client.table("speaking_attempts").insert(
            {
                "user_id": user_id,
                "level_code": level_code,
                "exercise_type": exercise_type,
                "prompt_text": prompt_text[:2000],
                "expected_text": expected_text[:2000],
                "audio_duration_seconds": audio_duration_seconds,
                "transcript": transcript[:8000],
                "stt_provider": stt_provider,
                "grammar_feedback": grammar_feedback,
                "pronunciation_score": pronunciation_score,
                "pronunciation_provider": pronunciation_provider,
                "pronunciation_details": pronunciation_details,
                "score": score,
            }
        )
    )
    if not data:
        raise RuntimeError("Speaking attempt could not be stored.")
    return data[0]


def list_speaking_attempts(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("speaking_attempts")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(limit)
    )


# --------------------------------------------------------------------------- #
# Listening
# --------------------------------------------------------------------------- #
def add_listening_attempt(
    client: Client,
    *,
    user_id: str,
    level_code: str,
    exercise_title: str,
    transcript: str,
    questions: list[dict[str, Any]],
    answers: list[dict[str, Any]],
    score_percent: float,
) -> dict[str, Any]:
    data = execute(
        client.table("listening_attempts").insert(
            {
                "user_id": user_id,
                "level_code": level_code,
                "exercise_title": exercise_title[:200],
                "transcript": transcript,
                "questions": questions,
                "answers": answers,
                "score_percent": round(max(0.0, min(100.0, score_percent)), 2),
                "completed_at": now_iso(),
            }
        )
    )
    if not data:
        raise RuntimeError("Listening attempt could not be stored.")
    return data[0]


def list_listening_attempts(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("listening_attempts")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(limit)
    )


# --------------------------------------------------------------------------- #
# Reading
# --------------------------------------------------------------------------- #
def add_reading_attempt(
    client: Client,
    *,
    user_id: str,
    level_code: str,
    passage_title: str,
    passage_text: str,
    questions: list[dict[str, Any]],
    answers: list[dict[str, Any]],
    score_percent: float,
) -> dict[str, Any]:
    data = execute(
        client.table("reading_attempts").insert(
            {
                "user_id": user_id,
                "level_code": level_code,
                "passage_title": passage_title[:200],
                "passage_text": passage_text,
                "questions": questions,
                "answers": answers,
                "score_percent": round(max(0.0, min(100.0, score_percent)), 2),
                "completed_at": now_iso(),
            }
        )
    )
    if not data:
        raise RuntimeError("Reading attempt could not be stored.")
    return data[0]


def list_reading_attempts(client: Client, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return execute(
        client.table("reading_attempts")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(limit)
    )


def get_reading_attempt(client: Client, user_id: str, attempt_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("reading_attempts")
        .select("*")
        .eq("id", attempt_id)
        .eq("user_id", user_id)
        .limit(1)
    )
