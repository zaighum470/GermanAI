"""Supabase access layer.

Security model
--------------
The application **only** uses the anon/publishable key. Data access is scoped
with the signed-in student's JWT, which means every query is evaluated by
Postgres Row Level Security (RLS) as that student.

The service-role key is deliberately not supported here. Seeding the
curriculum and other administrative work must be done from the Supabase SQL
editor/CLI, never from the Streamlit process.

Two client flavours:

``create_anon_client()``
    Only for auth endpoints (sign up, sign in, password reset). A fresh client
    is created per call so one student's session can never leak into another's.

``create_user_client(access_token)``
    For all table/RPC access. The access token is attached to PostgREST, so RLS
    policies such as ``user_id = auth.uid()`` apply to every statement.
"""

from __future__ import annotations

from supabase import Client, create_client

from backend.utils.errors import ConfigError, DatabaseError
from config import Settings, get_settings


def create_anon_client(settings: Settings | None = None) -> Client:
    """Create a Supabase client for authentication endpoints."""
    resolved = settings or get_settings()
    url, anon_key = resolved.require_supabase()
    try:
        return create_client(url, anon_key)
    except Exception as exc:  # pragma: no cover - depends on network/URL validity
        raise ConfigError(
            "Could not initialise the Supabase client. Check SUPABASE_URL and SUPABASE_ANON_KEY.",
        ) from exc


def create_user_client(access_token: str, settings: Settings | None = None) -> Client:
    """Create a client whose PostgREST requests run as the signed-in student."""
    token = (access_token or "").strip()
    if not token:
        raise ConfigError("A valid Supabase access token is required for this request.")

    client = create_anon_client(settings)
    try:
        # PostgREST reads the JWT and sets `request.jwt.claims`, which RLS uses.
        client.postgrest.auth(token)
    except Exception as exc:  # pragma: no cover - defensive
        raise DatabaseError("Could not scope the database session to your account.") from exc
    return client
