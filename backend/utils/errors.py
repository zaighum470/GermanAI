"""Domain exceptions with messages that are safe to show to students."""

from __future__ import annotations

from typing import Any


class GermanAIError(Exception):
    """Base class for expected application errors.

    ``str(error)`` is a developer-facing message; ``user_message`` is safe to
    render in the UI. Never include secrets, SQL or stack traces in
    ``user_message``.
    """

    default_user_message = "Something went wrong. Please try again."

    def __init__(
        self,
        message: str | None = None,
        *,
        user_message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message or self.default_user_message)
        self.user_message = user_message or self.default_user_message
        self.details = details or {}


class ConfigError(GermanAIError):
    default_user_message = (
        "The application is not configured correctly. Please contact the administrator."
    )


class ValidationError(GermanAIError):
    default_user_message = "Some of the information you entered is not valid. Please check it and try again."


class AuthenticationError(GermanAIError):
    default_user_message = "We could not sign you in. Please check your email and password."


class SessionExpiredError(AuthenticationError):
    default_user_message = "Your session has expired. Please sign in again."


class DatabaseError(GermanAIError):
    default_user_message = "We could not load your data. Please try again in a moment."


class NotFoundError(GermanAIError):
    default_user_message = "We could not find what you were looking for."


class AIError(GermanAIError):
    default_user_message = "The AI tutor is temporarily unavailable. Please try again."


class RateLimitError(AIError):
    default_user_message = "The AI tutor is busy right now. Please try again in a few seconds."


class AudioError(GermanAIError):
    default_user_message = "We could not process the audio. Please try recording again."


class AudioValidationError(AudioError):
    default_user_message = "That recording could not be used. Please record 2–60 seconds of clear speech."


class ContentGenerationError(AIError):
    default_user_message = "We could not prepare this exercise. Please try again."
