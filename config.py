"""Central configuration for GermanAI.

Resolution order (highest priority first):

1. Explicit overrides passed to :func:`load_settings`.
2. Streamlit secrets (``st.secrets``) — this is how Streamlit Community Cloud
   injects credentials in production.
3. Process environment variables / local ``.env`` file.
4. Safe defaults defined on :class:`Settings`.

Design notes
------------
* This module never imports Streamlit at import time, so the backend, CLI
  scripts and the test-suite can run without a Streamlit runtime.
* Secrets use ``SecretStr`` so they are masked in logs, tracebacks and
  ``repr()`` output.
* A model validator refuses to start if a Supabase *service-role* or *secret*
  key is provided as the anon key. The service-role key must never be shipped
  to Streamlit.
"""

from __future__ import annotations

import base64
import json
import os
from functools import lru_cache
from typing import Any, Literal, Mapping
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = "GermanAI"
APP_VERSION = "1.0.0"
APP_PHASE = 10  # Incremented at the end of every completed development phase.

Environment = Literal["development", "test", "production"]
ExplanationLanguage = Literal["english", "urdu", "both"]
TTSProvider = Literal["edge", "gtts"]
STTProvider = Literal["groq", "openai"]
PronunciationProvider = Literal["none", "azure"]


class Settings(BaseSettings):
    """Validated application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------------------------------------------------------------- general
    app_name: str = APP_NAME
    app_env: Environment = "development"
    log_level: str = "INFO"

    # -------------------------------------------------------------- supabase
    supabase_url: str = ""
    supabase_anon_key: SecretStr = SecretStr("")
    supabase_timeout_seconds: int = Field(default=20, ge=5, le=120)
    session_refresh_skew_seconds: int = Field(default=120, ge=0, le=3600)
    password_reset_redirect_url: str = ""

    # --------------------------------------------------------------- limits
    max_audio_upload_mb: int = Field(default=10, ge=1, le=50)
    max_writing_characters: int = Field(default=5000, ge=100, le=20000)

    # ------------------------------------------------------------------ groq
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-120b"
    groq_model_fast: str = "openai/gpt-oss-20b"
    groq_stt_model: str = "whisper-large-v3-turbo"
    llm_temperature: float = Field(default=0.4, ge=0.0, le=1.5)
    llm_max_tokens: int = Field(default=2048, ge=128, le=8192)
    llm_timeout_seconds: int = Field(default=60, ge=10, le=300)
    llm_max_retries: int = Field(default=2, ge=0, le=5)

    # ----------------------------------------------------------------- audio
    stt_provider: STTProvider = "groq"
    tts_provider: TTSProvider = "edge"
    tts_voice_de: str = "de-DE-KatjaNeural"
    pronunciation_provider: PronunciationProvider = "none"
    azure_speech_key: SecretStr = SecretStr("")
    azure_speech_region: str = ""

    # ------------------------------------------------------------ validation
    @field_validator("log_level")
    @classmethod
    def _normalise_log_level(cls, value: str) -> str:
        level = value.strip().upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        return level if level in allowed else "INFO"

    @field_validator("supabase_url")
    @classmethod
    def _normalise_url(cls, value: str) -> str:
        url = value.strip().rstrip("/")
        if not url:
            return ""
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("SUPABASE_URL must be a valid http(s) URL, e.g. https://xyz.supabase.co")
        if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1"}:
            raise ValueError("SUPABASE_URL must use https outside of local development")
        return url

    @model_validator(mode="after")
    def _reject_privileged_supabase_keys(self) -> "Settings":
        key = self.supabase_anon_key.get_secret_value().strip()
        if not key:
            return self
        if key.startswith("sb_secret_"):
            raise ValueError(
                "SUPABASE_ANON_KEY contains a Supabase secret key. "
                "Use the publishable/anon key only — the secret key bypasses RLS."
            )
        # Legacy Supabase keys are JWTs. Decode (without verifying) to inspect the role claim.
        parts = key.split(".")
        if len(parts) == 3:
            try:
                payload = parts[1] + "=" * (-len(parts[1]) % 4)
                claims = json.loads(base64.urlsafe_b64decode(payload.encode("ascii")))
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                return self
            if isinstance(claims, dict) and claims.get("role") == "service_role":
                raise ValueError(
                    "SUPABASE_ANON_KEY contains a service_role key. "
                    "The app must use the anon key so Row Level Security is enforced."
                )
        return self

    # --------------------------------------------------------------- helpers
    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_anon_key.get_secret_value().strip())

    @property
    def ai_configured(self) -> bool:
        return bool(self.groq_api_key.get_secret_value().strip())

    @property
    def is_configured(self) -> bool:
        """True when the credentials needed to boot the full MVP are present."""
        return self.supabase_configured and self.ai_configured

    def missing_required(self, *, include_ai: bool = True) -> list[str]:
        """Return the environment variable names that still need a value."""
        missing: list[str] = []
        if not self.supabase_url:
            missing.append("SUPABASE_URL")
        if not self.supabase_anon_key.get_secret_value().strip():
            missing.append("SUPABASE_ANON_KEY")
        if include_ai and not self.ai_configured:
            missing.append("GROQ_API_KEY")
        return missing

    def require_supabase(self) -> tuple[str, str]:
        """Return ``(url, anon_key)`` or raise a descriptive runtime error."""
        from backend.utils.errors import ConfigError

        missing = self.missing_required(include_ai=False)
        if missing:
            raise ConfigError(
                "Supabase is not configured. Missing: " + ", ".join(missing) + ". "
                "Add them to .env (local) or Streamlit secrets (deployment)."
            )
        return self.supabase_url, self.supabase_anon_key.get_secret_value().strip()

    def require_groq(self) -> str:
        from backend.utils.errors import ConfigError

        key = self.groq_api_key.get_secret_value().strip()
        if not key:
            raise ConfigError(
                "Groq is not configured. Add GROQ_API_KEY to .env or Streamlit secrets."
            )
        return key

    def redacted_summary(self) -> dict[str, Any]:
        """Diagnostics-safe view: booleans and non-secret values only."""
        return {
            "app_env": self.app_env,
            "supabase_url": self.supabase_url or "—",
            "supabase_key_set": self.supabase_configured,
            "groq_key_set": self.ai_configured,
            "groq_model": self.groq_model,
            "llm_temperature": self.llm_temperature,
            "stt_provider": self.stt_provider,
            "tts_provider": self.tts_provider,
            "tts_voice_de": self.tts_voice_de,
            "pronunciation_provider": self.pronunciation_provider,
            "log_level": self.log_level,
        }


_SECRET_KEYS_OF_INTEREST = {
    "supabase_url",
    "supabase_anon_key",
    "groq_api_key",
    "azure_speech_key",
    "azure_speech_region",
}


def _streamlit_secrets() -> dict[str, Any]:
    """Read Streamlit secrets without importing Streamlit in non-UI contexts.

    Supports both flat keys (``SUPABASE_URL = "..."``) and grouped sections
    (``[supabase] url = "..."``), because both styles are common in the wild.
    """
    try:
        import streamlit as st
    except Exception:  # pragma: no cover - Streamlit is optional outside the UI
        return {}

    try:
        secrets = st.secrets
        raw: dict[str, Any] = {key: secrets[key] for key in secrets}
    except Exception:
        return {}

    resolved: dict[str, Any] = {}
    for key, value in raw.items():
        normalised = str(key).strip().lower()
        if isinstance(value, Mapping):
            for child_key, child_value in value.items():
                resolved[f"{normalised}_{str(child_key).strip().lower()}"] = child_value
        else:
            resolved[normalised] = value

    # Only forward keys the Settings model can understand.
    known = set(Settings.model_fields)
    return {key: value for key, value in resolved.items() if key in known}


def load_settings(**overrides: Any) -> Settings:
    """Build a fresh :class:`Settings` instance (not cached)."""
    secrets = _streamlit_secrets()
    values: dict[str, Any] = {**secrets, **overrides}
    return Settings(**values)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide settings singleton. Call ``reload_settings()`` after edits."""
    return load_settings()


def reload_settings() -> Settings:
    get_settings.cache_clear()
    return get_settings()
