"""Supabase client construction tests (no network, mocked SDK factory)."""

from __future__ import annotations

import pytest

from backend.database import supabase_client
from backend.utils.errors import ConfigError
from config import Settings


class FakePostgrest:
    def __init__(self) -> None:
        self.token: str | None = None

    def auth(self, token: str) -> None:
        self.token = token


class FakeClient:
    def __init__(self) -> None:
        self.postgrest = FakePostgrest()


def test_anon_client_uses_project_credentials(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    captured: dict[str, str] = {}

    def fake_create(url: str, key: str) -> FakeClient:
        captured.update(url=url, key=key)
        return FakeClient()

    monkeypatch.setattr(supabase_client, "create_client", fake_create)
    supabase_client.create_anon_client(settings)
    assert captured == {
        "url": "https://demo-project.supabase.co",
        "key": "test-anon-key",
    }


def test_user_client_attaches_access_token(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    fake = FakeClient()
    monkeypatch.setattr(supabase_client, "create_client", lambda url, key: fake)

    client = supabase_client.create_user_client("student-jwt", settings)
    assert client.postgrest.token == "student-jwt"


def test_empty_token_is_rejected(settings: Settings) -> None:
    with pytest.raises(ConfigError, match="access token"):
        supabase_client.create_user_client("   ", settings)


def test_unconfigured_settings_raise_clear_error(unconfigured_settings: Settings) -> None:
    with pytest.raises(ConfigError, match="SUPABASE_URL"):
        supabase_client.create_anon_client(unconfigured_settings)


def test_client_factory_failure_is_wrapped(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    def explode(url: str, key: str):
        raise RuntimeError("invalid credentials")

    monkeypatch.setattr(supabase_client, "create_client", explode)
    with pytest.raises(ConfigError, match="Could not initialise"):
        supabase_client.create_anon_client(settings)
