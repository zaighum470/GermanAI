"""Session storage and token refresh.

Streamlit session state only ever holds credentials for the current browser
session; durable learner data lives in Supabase. Tokens are never written to
disk, cookies or URLs.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Any

from supabase import Client

from backend.database.supabase_client import create_anon_client, create_user_client
from backend.utils.errors import AuthenticationError, SessionExpiredError
from backend.utils.logging import get_logger
from config import Settings, get_settings

logger = get_logger(__name__)

SESSION_KEY = "ga_session"


@dataclass(frozen=True)
class SessionTokens:
    access_token: str
    refresh_token: str
    expires_at: int
    user_id: str
    email: str

    @classmethod
    def from_auth_response(cls, response: Any) -> "SessionTokens | None":
        session = getattr(response, "session", None)
        user = getattr(response, "user", None)
        if not session or not user:
            return None
        expires_at = getattr(session, "expires_at", None)
        if not expires_at:
            expires_at = int(time.time()) + int(getattr(session, "expires_in", 3600) or 3600)
        return cls(
            access_token=str(session.access_token),
            refresh_token=str(session.refresh_token),
            expires_at=int(expires_at),
            user_id=str(user.id),
            email=str(getattr(user, "email", "") or ""),
        )

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "SessionTokens | None":
        try:
            tokens = cls(
                access_token=str(data["access_token"]),
                refresh_token=str(data["refresh_token"]),
                expires_at=int(data["expires_at"]),
                user_id=str(data["user_id"]),
                email=str(data.get("email", "")),
            )
        except (KeyError, TypeError, ValueError):
            return None
        return tokens if tokens.access_token and tokens.refresh_token else None

    def needs_refresh(self, skew_seconds: int = 120) -> bool:
        return self.expires_at - int(time.time()) <= max(0, skew_seconds)

    def as_mapping(self) -> dict[str, Any]:
        return asdict(self)


def save_session(tokens: SessionTokens) -> None:
    import streamlit as st

    st.session_state[SESSION_KEY] = tokens.as_mapping()


def load_session() -> SessionTokens | None:
    import streamlit as st

    raw = st.session_state.get(SESSION_KEY)
    if not raw:
        return None
    if isinstance(raw, SessionTokens):
        return raw
    if isinstance(raw, dict):
        return SessionTokens.from_mapping(raw)
    return None


def clear_session() -> None:
    import streamlit as st

    for key in list(st.session_state.keys()):
        if key == SESSION_KEY or key.startswith("ga_"):
            st.session_state.pop(key, None)


def refresh_session(tokens: SessionTokens, settings: Settings | None = None) -> SessionTokens:
    client = create_anon_client(settings)
    try:
        response = client.auth.refresh_session(tokens.refresh_token)
    except Exception as exc:  # noqa: BLE001
        logger.info("Token refresh failed: %s", type(exc).__name__)
        clear_session()
        raise SessionExpiredError("Session refresh failed.") from exc
    refreshed = SessionTokens.from_auth_response(response)
    if not refreshed:
        clear_session()
        raise SessionExpiredError("Session refresh returned no session.")
    save_session(refreshed)
    return refreshed


def get_session(settings: Settings | None = None) -> SessionTokens:
    """Return a valid session, refreshing the access token when needed."""
    resolved = settings or get_settings()
    tokens = load_session()
    if not tokens:
        raise AuthenticationError("No active session.")
    if tokens.needs_refresh(resolved.session_refresh_skew_seconds):
        tokens = refresh_session(tokens, resolved)
    return tokens


def get_user_client(settings: Settings | None = None) -> tuple[Client, SessionTokens]:
    resolved = settings or get_settings()
    tokens = get_session(resolved)
    return create_user_client(tokens.access_token, resolved), tokens
