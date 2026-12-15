"""Supabase Auth operations with student-friendly error messages."""

from __future__ import annotations

from dataclasses import dataclass

from supabase import Client

from backend.auth.session import (
    SessionTokens,
    clear_session,
    load_session,
    save_session,
)
from backend.database.supabase_client import create_anon_client
from backend.utils.errors import AuthenticationError, RateLimitError, ValidationError
from backend.utils.logging import get_logger
from backend.utils.validation import validate_email_address, validate_password
from config import Settings, get_settings

logger = get_logger(__name__)


@dataclass(frozen=True)
class AuthOutcome:
    signed_in: bool
    needs_confirmation: bool = False
    message: str = ""


def _auth_error_message(exc: Exception) -> str:
    """Map provider errors to a safe, actionable message."""
    raw = str(exc).lower()
    if "rate limit" in raw or "too many" in raw:
        return "Too many attempts. Please wait a minute and try again."
    if "already registered" in raw or "already exists" in raw:
        return "An account with this email already exists. Try signing in instead."
    if "email not confirmed" in raw or "not confirmed" in raw:
        return "Please confirm your email address first. Check your inbox for the confirmation link."
    if "invalid login" in raw or "invalid credentials" in raw or "invalid_grant" in raw:
        return "Incorrect email or password."
    if "password" in raw and ("weak" in raw or "short" in raw):
        return "Choose a stronger password: at least 8 characters with a letter and a number."
    if "signup" in raw and "disabled" in raw:
        return "Sign-ups are currently disabled. Please contact the administrator."
    return "We could not complete that request. Please try again."


def _handle_auth_exception(exc: Exception, *, rate_limit: bool = False) -> AuthenticationError:
    if rate_limit or "rate limit" in str(exc).lower() or "too many" in str(exc).lower():
        return RateLimitError(str(exc), user_message=_auth_error_message(exc))
    return AuthenticationError(str(exc), user_message=_auth_error_message(exc))


def sign_up(email: str, password: str, full_name: str, settings: Settings | None = None) -> AuthOutcome:
    resolved = settings or get_settings()
    clean_email = validate_email_address(email)
    clean_password = validate_password(password)
    client = create_anon_client(resolved)

    try:
        import streamlit as st

        app_url = st.secrets.get(
            "APP_URL",
            "http://localhost:8501"
        )

        response = client.auth.sign_up(
            {
                "email": clean_email,
                "password": clean_password,
                "options": {
                    "data": {
                        "full_name": (full_name or "").strip()[:120]
                    },
                    "email_redirect_to": app_url,
                },
            }
        )

        # Keep your existing response handling here.

response = client.auth.sign_up(
    {
        "email": clean_email,
        "password": clean_password,
        "options": {
            "data": {
                "full_name": (full_name or "").strip()[:120]
            },
            "email_redirect_to": APP_URL,
        },
    }
)
    except Exception as exc:  # noqa: BLE001
        logger.info("Sign-up failed: %s", type(exc).__name__)
        raise _handle_auth_exception(exc) from exc

    tokens = SessionTokens.from_auth_response(response)
    if tokens:
        save_session(tokens)
        return AuthOutcome(signed_in=True, message="Your account is ready. Let's set up your learning plan.")
    return AuthOutcome(
        signed_in=False,
        needs_confirmation=True,
        message=(
            "Account created. Check your email for a confirmation link, then sign in. "
            "If it does not arrive within a minute, check your spam folder or resend it below."
        ),
    )


def sign_in(email: str, password: str, settings: Settings | None = None) -> AuthOutcome:
    resolved = settings or get_settings()
    clean_email = validate_email_address(email)
    if not str(password or ""):
        raise ValidationError("Password is required.", user_message="Please enter your password.")
    client = create_anon_client(resolved)
    try:
        response = client.auth.sign_in_with_password(
            {"email": clean_email, "password": password}
        )
    except Exception as exc:  # noqa: BLE001
        logger.info("Sign-in failed: %s", type(exc).__name__)
        raise _handle_auth_exception(exc, rate_limit="rate limit" in str(exc).lower()) from exc

    tokens = SessionTokens.from_auth_response(response)
    if not tokens:
        raise AuthenticationError("Sign-in returned no session.")
    save_session(tokens)
    return AuthOutcome(signed_in=True, message="Welcome back.")


def sign_out(settings: Settings | None = None) -> None:
    resolved = settings or get_settings()
    tokens = load_session()
    if tokens:
        try:
            client: Client = create_anon_client(resolved)
            client.auth.set_session(tokens.access_token, tokens.refresh_token)
            client.auth.sign_out()
        except Exception as exc:  # noqa: BLE001 - local sign-out must always succeed
            logger.info("Remote sign-out skipped: %s", type(exc).__name__)
    clear_session()


def request_password_reset(email: str, settings: Settings | None = None) -> str:
    resolved = settings or get_settings()
    clean_email = validate_email_address(email)
    options = {}
    if resolved.password_reset_redirect_url:
        options["redirect_to"] = resolved.password_reset_redirect_url
    client = create_anon_client(resolved)
    try:
        client.auth.reset_password_for_email(clean_email, options or None)
    except Exception as exc:  # noqa: BLE001
        logger.info("Password reset failed: %s", type(exc).__name__)
        raise _handle_auth_exception(exc) from exc
    return (
        "If an account exists for that email, a reset link is on its way. "
        "The link opens your Supabase project's configured redirect URL."
    )


def resend_confirmation(email: str, settings: Settings | None = None) -> str:
    resolved = settings or get_settings()
    clean_email = validate_email_address(email)
    client = create_anon_client(resolved)
    try:
        client.auth.resend({"type": "signup", "email": clean_email})
    except Exception as exc:  # noqa: BLE001
        logger.info("Resend confirmation failed: %s", type(exc).__name__)
        raise _handle_auth_exception(exc) from exc
    return "Confirmation email sent. Check your inbox and spam folder."


def update_password(new_password: str, settings: Settings | None = None) -> str:
    resolved = settings or get_settings()
    clean_password = validate_password(new_password)
    tokens = load_session()
    if not tokens:
        raise AuthenticationError("No active session.")
    client = create_anon_client(resolved)
    try:
        client.auth.set_session(tokens.access_token, tokens.refresh_token)
        client.auth.update_user({"password": clean_password})
    except Exception as exc:  # noqa: BLE001
        logger.info("Password update failed: %s", type(exc).__name__)
        raise _handle_auth_exception(exc) from exc
    return "Your password has been updated."
