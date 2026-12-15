"""Speech-to-text through Groq Whisper."""

from __future__ import annotations

from groq import APIConnectionError, APIStatusError, APITimeoutError, Groq, RateLimitError as GroqRateLimitError

from backend.audio.validation import audio_suffix, validate_audio
from backend.utils.errors import AIError, AudioError, RateLimitError
from backend.utils.logging import get_logger
from config import Settings, get_settings

logger = get_logger(__name__)


def transcribe(
    audio: bytes,
    *,
    filename: str = "recording.wav",
    settings: Settings | None = None,
    language: str = "de",
) -> str:
    resolved = settings or get_settings()
    suffix = validate_audio(audio, filename, max_megabytes=resolved.max_audio_upload_mb)
    client = Groq(
        api_key=resolved.require_groq(),
        timeout=float(resolved.llm_timeout_seconds),
        max_retries=resolved.llm_max_retries,
    )
    try:
        result = client.audio.transcriptions.create(
            model=resolved.groq_stt_model,
            file=(f"recording{suffix}", audio),
            language=language,
            response_format="text",
            temperature=0.0,
        )
    except GroqRateLimitError as exc:
        raise RateLimitError(
            str(exc),
            user_message="Speech recognition is busy. Please wait a few seconds and try again.",
        ) from exc
    except APITimeoutError as exc:
        raise AIError(
            str(exc), user_message="Speech recognition timed out. Please try a shorter recording."
        ) from exc
    except APIConnectionError as exc:
        raise AIError(
            str(exc), user_message="Could not reach the speech service. Check your connection."
        ) from exc
    except APIStatusError as exc:
        logger.warning("Groq STT HTTP %s", getattr(exc, "status_code", "?"))
        raise AudioError(
            str(exc), user_message="We could not transcribe that recording. Please try again."
        ) from exc

    text = result if isinstance(result, str) else str(getattr(result, "text", "") or "")
    cleaned = " ".join(text.split())
    if not cleaned:
        raise AudioError("Empty transcription.")
    return cleaned
