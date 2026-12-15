"""Smoke test: the Streamlit entrypoint renders without exceptions.

Uses Streamlit's own AppTest harness, so no browser or server is required.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import config
from config import Settings

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture()
def app_test(monkeypatch: pytest.MonkeyPatch) -> AppTest:
    clean = Settings(_env_file=None, app_env="test")
    monkeypatch.setattr(config, "get_settings", lambda: clean)
    return AppTest.from_file(APP_PATH, default_timeout=20)


def test_unconfigured_screen_renders(app_test: AppTest) -> None:
    app_test.run()
    assert not app_test.exception, [str(exc) for exc in app_test.exception]
    rendered = " ".join(block.value for block in app_test.markdown)
    assert "GermanAI" in rendered
    assert "Setup required" in rendered or "Almost ready" in rendered


def test_missing_credentials_are_explained(app_test: AppTest) -> None:
    app_test.run()
    warnings = " ".join(warning.value for warning in app_test.warning)
    assert "SUPABASE_URL" in warnings
    assert "SUPABASE_ANON_KEY" in warnings
