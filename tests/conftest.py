"""Shared pytest fixtures.

Tests must never read a developer's real `.env` or hit the network. All
Supabase/Groq calls are mocked unless a test explicitly opts in.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
from config import Settings  # noqa: E402

ALL_ENV_VARS = [name.upper() for name in Settings.model_fields]


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests independent of the developer's shell, `.env` and secrets."""
    for name in ALL_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(config, "_streamlit_secrets", lambda: {})
    config.get_settings.cache_clear()


@pytest.fixture()
def settings() -> Settings:
    """Fully configured settings built without reading any .env file."""
    return Settings(
        _env_file=None,
        app_env="test",
        supabase_url="https://demo-project.supabase.co",
        supabase_anon_key="test-anon-key",
        groq_api_key="gsk-test-key",
    )


@pytest.fixture()
def unconfigured_settings() -> Settings:
    return Settings(_env_file=None, app_env="test")
