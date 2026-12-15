"""Speaking practice: STT, grammar feedback, optional pronunciation scoring."""

from __future__ import annotations

from typing import Any

from backend.audio import pronunciation, stt
from backend.audio.validation import audio_suffix
from backend.auth.guard import StudentContext
from backend.database.repositories import attempts_repo
from backend.services import activity_service, content_library
from backend.utils.logging import get_logger
from config import get_settings

logger = get_logger(__name__)


def prompts(level: str) -> list[dict[str, Any]]:
    return content_library.speaking_prompts(level)


def evaluate(
    context: StudentContext,
    *,
    level: str,
    prompt: dict[str, Any],
    audio: bytes,
    filename: str = "recording.wav",
) -> dict[str, Any]:
    from backend.ai.chains.writing import evaluate_writing

    settings = get_settings()
    transcript = stt.transcribe(audio, filename=filename, settings=settings)
    expected = str(prompt.get("expected") or "").strip()
    task_prompt = (
        f"Speaking task: {prompt.get('prompt', '')}. "
        + (f"Model answer: {expected}." if expected else "")
        + " Evaluate the spoken German transcript: grammar, vocabulary, task completion."
    )
    evaluation = evaluate_writing(
        settings,
        level=level,
        text=transcript,
        task_type="speaking",
        task_prompt=task_prompt,
        language=context.explanation_language,
    )

    pronunciation_result = None
    if expected and audio_suffix(filename) == ".wav":
        try:
            pronunciation_result = pronunciation.assess(
                audio, expected, settings=settings
            )
        except Exception as exc:  # noqa: BLE001 - optional enhancement
            logger.info("Pronunciation assessment skipped: %s", type(exc).__name__)

    score = float(evaluation.score)
    if pronunciation_result is not None:
        score = round((score * 0.7) + (pronunciation_result.score * 0.3), 1)

    attempt = attempts_repo.add_speaking_attempt(
        context.client,
        user_id=context.user_id,
        level_code=level,
        exercise_type=str(prompt.get("type") or "guided"),
        prompt_text=str(prompt.get("prompt", "")),
        expected_text=expected,
        audio_duration_seconds=None,
        transcript=transcript,
        stt_provider=settings.stt_provider,
        grammar_feedback=evaluation.model_dump(),
        pronunciation_score=(
            pronunciation_result.score if pronunciation_result is not None else None
        ),
        pronunciation_provider=(
            pronunciation_result.provider if pronunciation_result is not None else None
        ),
        pronunciation_details=(
            pronunciation_result.as_details() if pronunciation_result is not None else {}
        ),
        score=int(round(score)),
    )
    activity_service.record(context.client, minutes=4, xp=15)
    return {
        "transcript": transcript,
        "evaluation": evaluation.model_dump(),
        "pronunciation": pronunciation_result.as_details() if pronunciation_result else None,
        "score": int(round(score)),
        "attempt": attempt,
    }


def pronunciation_enabled() -> bool:
    return pronunciation.is_enabled(get_settings())


def history(context: StudentContext, limit: int = 10) -> list[dict[str, Any]]:
    return attempts_repo.list_speaking_attempts(context.client, context.user_id, limit=limit)
