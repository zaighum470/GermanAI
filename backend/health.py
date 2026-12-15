"""Connectivity diagnostics for configuration, Supabase and Groq.

Used by ``scripts/check_connections.py`` and the Phase 1 status screen. These
checks only hit public health endpoints / list endpoints and never print
credentials.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

from config import Settings, get_settings

GROQ_MODELS_URL = "https://api.groq.com/openai/v1/models"


@dataclass(frozen=True)
class HealthCheck:
    name: str
    ok: bool
    detail: str
    latency_ms: int | None = None


def check_supabase(settings: Settings | None = None) -> HealthCheck:
    resolved = settings or get_settings()
    if not resolved.supabase_configured:
        return HealthCheck("supabase", False, "SUPABASE_URL / SUPABASE_ANON_KEY are missing")

    url, anon_key = resolved.require_supabase()
    started = time.perf_counter()
    try:
        response = httpx.get(
            f"{url}/auth/v1/health",
            headers={"apikey": anon_key, "Authorization": f"Bearer {anon_key}"},
            timeout=resolved.supabase_timeout_seconds,
        )
    except httpx.HTTPError as exc:
        return HealthCheck("supabase", False, f"Network error: {type(exc).__name__}")
    latency = int((time.perf_counter() - started) * 1000)

    if response.status_code != 200:
        return HealthCheck("supabase", False, f"Auth health returned HTTP {response.status_code}", latency)

    version = ""
    try:
        version = str(response.json().get("version", ""))
    except ValueError:
        pass
    detail = f"Reachable{f' (auth v{version})' if version else ''}"
    return HealthCheck("supabase", True, detail, latency)


def check_groq(settings: Settings | None = None) -> HealthCheck:
    resolved = settings or get_settings()
    if not resolved.ai_configured:
        return HealthCheck("groq", False, "GROQ_API_KEY is missing")

    started = time.perf_counter()
    try:
        response = httpx.get(
            GROQ_MODELS_URL,
            headers={"Authorization": f"Bearer {resolved.require_groq()}"},
            timeout=resolved.llm_timeout_seconds,
        )
    except httpx.HTTPError as exc:
        return HealthCheck("groq", False, f"Network error: {type(exc).__name__}")
    latency = int((time.perf_counter() - started) * 1000)

    if response.status_code == 401:
        return HealthCheck("groq", False, "Invalid GROQ_API_KEY", latency)
    if response.status_code != 200:
        return HealthCheck("groq", False, f"Models endpoint returned HTTP {response.status_code}", latency)

    try:
        model_count = len(response.json().get("data", []))
    except ValueError:
        model_count = 0
    detail = f"Key valid — {model_count} models available"
    return HealthCheck("groq", True, detail, latency)


def run_checks(settings: Settings | None = None) -> list[HealthCheck]:
    return [check_supabase(settings), check_groq(settings)]
