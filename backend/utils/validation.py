"""Input validation helpers shared by the UI and services."""

from __future__ import annotations

import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from email_validator import EmailNotValidError, validate_email

from backend.utils.errors import ValidationError

PASSWORD_MIN_LENGTH = 8
_NAME_MAX_LENGTH = 120

_GERMAN_TEXT_RE = re.compile(r"[A-Za-zÄÖÜäöüß0-9\s.,!?;:'\"()\-–—\n]")


def clean_text(value: str | None, *, max_length: int, field: str = "text", allow_empty: bool = True) -> str:
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value or "")).strip()
    if not cleaned and not allow_empty:
        raise ValidationError(f"{field} is required.", user_message=f"Please enter your {field.lower()}.")
    if len(cleaned) > max_length:
        raise ValidationError(
            f"{field} exceeds {max_length} characters.",
            user_message=f"Your {field.lower()} is too long (maximum {max_length} characters).",
        )
    return cleaned


def validate_email_address(email: str) -> str:
    try:
        result = validate_email(str(email or "").strip(), check_deliverability=False)
        return result.normalized.lower()
    except EmailNotValidError as exc:
        raise ValidationError(
            f"Invalid email: {exc}",
            user_message="Please enter a valid email address.",
        ) from exc


def validate_password(password: str) -> str:
    value = str(password or "")
    if len(value) < PASSWORD_MIN_LENGTH:
        raise ValidationError(
            "Password too short.",
            user_message=f"Your password must be at least {PASSWORD_MIN_LENGTH} characters long.",
        )
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValidationError(
            "Password must contain a letter and a number.",
            user_message="Use at least one letter and one number in your password.",
        )
    if len(value) > 128:
        raise ValidationError("Password too long.", user_message="Your password is too long.")
    return value


def count_words(text: str) -> int:
    return len([word for word in re.split(r"\s+", str(text or "").strip()) if word])


def validate_german_text(text: str, *, max_length: int, min_words: int = 1, field: str = "text") -> str:
    cleaned = clean_text(text, max_length=max_length, field=field, allow_empty=False)
    if count_words(cleaned) < min_words:
        raise ValidationError(
            f"{field} needs at least {min_words} words.",
            user_message=f"Please write at least {min_words} words.",
        )
    return cleaned


def validate_choice(value: str, allowed: set[str] | tuple[str, ...], *, field: str) -> str:
    cleaned = str(value or "").strip()
    if cleaned not in allowed:
        raise ValidationError(
            f"Invalid {field}: {cleaned!r}",
            user_message="Please choose one of the available options.",
        )
    return cleaned


def validate_timezone(name: str) -> str:
    candidate = str(name or "UTC").strip() or "UTC"
    try:
        ZoneInfo(candidate)
    except (ZoneInfoNotFoundError, ValueError, KeyError) as exc:
        raise ValidationError(
            f"Unknown timezone: {candidate}",
            user_message="Please choose a valid timezone.",
        ) from exc
    return candidate


def sanitise_short(value: str, limit: int = 300) -> str:
    """Collapse whitespace and bound length (for titles, categories, etc.)."""
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]
