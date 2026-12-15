"""Health-check tests with a mocked HTTP layer (no network access)."""

from __future__ import annotations

import pytest

from backend import health
from config import Settings


class FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None) -> None:
        self.status_code = status_code
        self._payload = payload or {}

    def json(self) -> dict:
        return self._payload


def test_supabase_check_reports_success(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(health.httpx, "get", lambda *a, **k: FakeResponse(200, {"version": "2.0.0"}))
    result = health.check_supabase(settings)
    assert result.ok is True
    assert "2.0.0" in result.detail
    assert result.latency_ms is not None


def test_supabase_check_handles_http_error(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(health.httpx, "get", lambda *a, **k: FakeResponse(503))
    result = health.check_supabase(settings)
    assert result.ok is False
    assert "503" in result.detail


def test_supabase_check_handles_network_failure(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    def explode(*args, **kwargs):
        raise health.httpx.ConnectError("connection refused")

    monkeypatch.setattr(health.httpx, "get", explode)
    result = health.check_supabase(settings)
    assert result.ok is False
    assert "Network error" in result.detail


def test_unconfigured_supabase_is_reported(unconfigured_settings: Settings) -> None:
    result = health.check_supabase(unconfigured_settings)
    assert result.ok is False
    assert "missing" in result.detail


def test_groq_check_reports_model_count(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(health.httpx, "get", lambda *a, **k: FakeResponse(200, {"data": [{}, {}]}))
    result = health.check_groq(settings)
    assert result.ok is True
    assert "2 models" in result.detail


def test_groq_check_rejects_invalid_key(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(health.httpx, "get", lambda *a, **k: FakeResponse(401))
    result = health.check_groq(settings)
    assert result.ok is False
    assert "Invalid" in result.detail


def test_run_checks_returns_both_services(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(health.httpx, "get", lambda *a, **k: FakeResponse(200, {"data": []}))
    checks = health.run_checks(settings)
    assert [check.name for check in checks] == ["supabase", "groq"]
    assert all(check.ok for check in checks)
