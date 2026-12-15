"""Audio upload validation (format and size)."""

from __future__ import annotations

from backend.utils.errors import AudioValidationError

ALLOWED_AUDIO = {
    ".wav": "audio/wav",
    ".webm": "audio/webm",
    ".ogg": "audio/ogg",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
}

_MAGIC = {
    ".wav": (b"RIFF",),
    ".webm": (b"\x1a\x45\xdf\xa3",),
    ".ogg": (b"OggS",),
    ".mp3": (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf4"),
    ".m4a": (b"ftyp",),
}


def audio_suffix(filename: str | None) -> str:
    name = str(filename or "").lower()
    for suffix in ALLOWED_AUDIO:
        if name.endswith(suffix):
            return suffix
    return ""


def validate_audio(data: bytes | None, filename: str | None, *, max_megabytes: int = 10) -> str:
    """Validate an uploaded recording and return its suffix.

    Streamlit's ``st.audio_input`` normally provides WAV; webm and ogg are
    accepted for browser compatibility.
    """
    if not data:
        raise AudioValidationError("Empty audio upload.")
    if len(data) < 512:
        raise AudioValidationError("Recording is too short to process.")
    if len(data) > max_megabytes * 1024 * 1024:
        raise AudioValidationError(
            "Recording is too large.",
            user_message=f"That recording is too large. Keep it under {max_megabytes} MB and 60 seconds.",
        )
    suffix = audio_suffix(filename)
    if not suffix:
        raise AudioValidationError(
            f"Unsupported audio format: {filename!r}",
            user_message="Please record audio in WAV, WebM, OGG, MP3 or M4A format.",
        )
    header = data[:12]
    if not any(header.startswith(magic) or magic in header for magic in _MAGIC[suffix]):
        raise AudioValidationError(
            f"Audio header does not match {suffix}",
            user_message="That file does not look like valid audio. Please record again.",
        )
    return suffix


def content_type_for(suffix: str) -> str:
    return ALLOWED_AUDIO.get(suffix, "application/octet-stream")
