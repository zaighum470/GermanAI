"""Text-to-speech with edge-tts and a gTTS fallback.

Both output formats are MP3, which Streamlit plays directly in the browser.
Audio is returned as bytes and never written to disk.
"""

from __future__ import annotations

import hashlib
import threading
from io import BytesIO

import edge_tts
from gtts import gTTS

from backend.utils.errors import AudioError
from backend.utils.logging import get_logger
from config import Settings, get_settings

logger = get_logger(__name__)
MAX_TTS_CHARACTERS = 1200

_CACHE_LOCK = threading.Lock()
_AUDIO_CACHE: dict[str, bytes] = {}
_AUDIO_ERRORS: dict[str, str] = {}
_INFLIGHT: set[str] = set()


def cache_key(text: str, *, voice: str, provider: str) -> str:
    raw = f"{provider}|{voice}|{text}".encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()


def get_cached_audio(key: str) -> bytes | None:
    with _CACHE_LOCK:
        return _AUDIO_CACHE.get(key)


def get_cached_error(key: str) -> str | None:
    with _CACHE_LOCK:
        return _AUDIO_ERRORS.get(key)


def is_inflight(key: str) -> bool:
    with _CACHE_LOCK:
        return key in _INFLIGHT


def _store_audio(key: str, audio: bytes) -> None:
    with _CACHE_LOCK:
        _AUDIO_CACHE[key] = audio
        _AUDIO_ERRORS.pop(key, None)
        _INFLIGHT.discard(key)


def _store_error(key: str, message: str) -> None:
    with _CACHE_LOCK:
        _AUDIO_ERRORS[key] = message
        _INFLIGHT.discard(key)


def start_synthesis(
    text: str,
    *,
    settings: Settings | None = None,
    voice: str | None = None,
) -> str:
    """Start TTS in a background thread and return a cache key.

    Safe to call multiple times for the same text; only one synthesis runs.
    The result (or error) is stored in a module-level cache that the UI polls.
    """
    resolved = settings or get_settings()
    cleaned = " ".join(str(text or "").split()).strip()
    if not cleaned:
        raise AudioError("There is no text to speak.")
    if len(cleaned) > MAX_TTS_CHARACTERS:
        cleaned = cleaned[:MAX_TTS_CHARACTERS].rsplit(" ", 1)[0] + "..."
    selected_voice = voice or resolved.tts_voice_de
    key = cache_key(cleaned, voice=selected_voice, provider=resolved.tts_provider)

    with _CACHE_LOCK:
        if key in _AUDIO_CACHE or key in _INFLIGHT:
            return key
        _INFLIGHT.add(key)
        _AUDIO_ERRORS.pop(key, None)

    def _worker() -> None:
        try:
            audio = synthesize(cleaned, settings=resolved, voice=selected_voice, _cleaned=True)
            _store_audio(key, audio)
        except Exception as exc:  # noqa: BLE001
            message = getattr(exc, "user_message", None) or "The audio service is unavailable right now. Please try again."
            logger.info("Background TTS failed: %s", type(exc).__name__)
            _store_error(key, str(message))

    thread = threading.Thread(target=_worker, name=f"tts-{key[:8]}", daemon=True)
    thread.start()
    return key


def _edge_tts(text: str, voice: str) -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+0%")
    buffer = BytesIO()
    for chunk in communicate.stream_sync():
        if chunk.get("type") == "audio" and chunk.get("data"):
            buffer.write(chunk["data"])
    audio = buffer.getvalue()
    if not audio:
        raise AudioError("edge-tts returned empty audio.")
    return audio


def _gtts(text: str) -> bytes:
    buffer = BytesIO()
    gTTS(text=text, lang="de", slow=False).write_to_fp(buffer)
    audio = buffer.getvalue()
    if not audio:
        raise AudioError("gTTS returned empty audio.")
    return audio


def synthesize(
    text: str,
    *,
    settings: Settings | None = None,
    voice: str | None = None,
    _cleaned: bool = False,
) -> bytes:
    resolved = settings or get_settings()
    cleaned = text if _cleaned else " ".join(str(text or "").split()).strip()
    if not cleaned:
        raise AudioError("There is no text to speak.")
    if len(cleaned) > MAX_TTS_CHARACTERS:
        cleaned = cleaned[:MAX_TTS_CHARACTERS].rsplit(" ", 1)[0] + "..."

    if resolved.tts_provider == "edge":
        try:
            return _edge_tts(cleaned, voice or resolved.tts_voice_de)
        except Exception as exc:  # noqa: BLE001 - provider is unofficial and flaky
            logger.info("edge-tts failed (%s), falling back to gTTS", type(exc).__name__)
    try:
        return _gtts(cleaned)
    except Exception as exc:  # noqa: BLE001
        logger.warning("gTTS failed: %s", type(exc).__name__)
        raise AudioError(
            str(exc), user_message="The audio service is unavailable right now. Please try again."
        ) from exc
