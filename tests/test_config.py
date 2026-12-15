"""Configuration validation and credential-safety tests."""

from __future__ import annotations

import base64
import json

import pytest
from pydantic import ValidationError

import config
from config import Settings


def _jwt(payload: dict) -> str:
    def encode(data: dict) -> str:
        raw = json.dumps(data).encode()
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    return f"{encode({'alg': 'HS256', 'typ': 'JWT'})}.{encode(payload)}.signature"


def test_defaults_are_safe(unconfigured_settings: Settings) -> None:
    assert unconfigured_settings.supabase_configured is False
    assert unconfigured_settings.ai_configured is False
    assert unconfigured_settings.is_configured is False
    assert unconfigured_settings.missing_required() == [
        "SUPABASE_URL",
        "SUPABASE_ANON_KEY",
        "GROQ_API_KEY",
    ]


def test_url_is_normalised(settings: Settings) -> None:
    custom = Settings(_env_file=None, supabase_url="https://demo.supabase.co/")
    assert custom.supabase_url == "https://demo.supabase.co"


@pytest.mark.parametrize(
    "url",
    ["demo.supabase.co", "ftp://demo.supabase.co", "https://", "http://evil.example.com"],
)
def test_invalid_urls_are_rejected(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supabase_url=url)


def test_local_http_is_allowed() -> None:
    local = Settings(_env_file=None, supabase_url="http://localhost:54321")
    assert local.supabase_url == "http://localhost:54321"


def test_service_role_jwt_is_rejected() -> None:
    with pytest.raises(ValidationError, match="service_role"):
        Settings(_env_file=None, supabase_anon_key=_jwt({"role": "service_role"}))


def test_secret_api_key_prefix_is_rejected() -> None:
    with pytest.raises(ValidationError, match="secret key"):
        Settings(_env_file=None, supabase_anon_key="sb_secret_abc123")


def test_anon_role_jwt_is_accepted() -> None:
    anon = Settings(
        _env_file=None,
        supabase_url="https://demo.supabase.co",
        supabase_anon_key=_jwt({"role": "anon"}),
    )
    assert anon.supabase_configured is True


def test_secrets_are_masked_in_repr(settings: Settings) -> None:
    rendered = repr(settings)
    assert "test-anon-key" not in rendered
    assert "gsk-test-key" not in rendered


def test_redacted_summary_contains_no_secrets(settings: Settings) -> None:
    summary = settings.redacted_summary()
    assert summary["supabase_key_set"] is True
    assert summary["groq_key_set"] is True
    assert all("test-anon-key" != str(value) for value in summary.values())
    assert all("gsk-test-key" != str(value) for value in summary.values())


def test_streamlit_secrets_override_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://from-env.supabase.co")
    monkeypatch.setattr(
        config,
        "_streamlit_secrets",
        lambda: {"supabase_url": "https://from-secrets.supabase.co"},
    )
    resolved = config.load_settings()
    assert resolved.supabase_url == "https://from-secrets.supabase.co"


def test_explicit_overrides_beat_all_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        config,
        "_streamlit_secrets",
        lambda: {"supabase_url": "https://from-secrets.supabase.co"},
    )
    resolved = config.load_settings(supabase_url="https://explicit.supabase.co")
    assert resolved.supabase_url == "https://explicit.supabase.co"


def test_missing_required_ignores_ai_when_asked(settings: Settings) -> None:
    no_groq = Settings(_env_file=None)
    assert no_groq.missing_required(include_ai=False) == ["SUPABASE_URL", "SUPABASE_ANON_KEY"]
    assert settings.missing_required(include_ai=False) == []
