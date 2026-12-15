"""Shared chain invocation, retry and error mapping."""

from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel

from backend.utils.errors import AIError, ContentGenerationError, RateLimitError
from backend.utils.logging import get_logger

SchemaT = TypeVar("SchemaT", bound=BaseModel)

logger = get_logger(__name__)


def _is_rate_limit(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    return "ratelimit" in name or "rate limit" in text or "429" in text or "too many requests" in text


def _is_auth_error(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    return "authentication" in name or "invalid api key" in text or "401" in text


def invoke_structured(
    chain: Any,
    inputs: dict[str, Any],
    schema: type[SchemaT],
    *,
    attempts: int = 2,
) -> SchemaT:
    """Invoke a structured-output chain, retrying once on invalid output.

    API/rate-limit failures are mapped to domain errors so the UI can show a
    useful message instead of a stack trace.
    """
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            result = chain.invoke(inputs)
            if isinstance(result, schema):
                return result
            if isinstance(result, dict):
                return schema.model_validate(result)
            return schema.model_validate(result)
        except Exception as exc:  # noqa: BLE001 - provider errors vary by version
            last_error = exc
            if _is_rate_limit(exc):
                raise RateLimitError(str(exc)) from exc
            if _is_auth_error(exc):
                raise AIError(
                    str(exc),
                    user_message="The AI service key is invalid. Please contact the administrator.",
                ) from exc
            logger.warning(
                "Structured chain attempt %s/%s failed: %s",
                attempt,
                attempts,
                type(exc).__name__,
            )
    logger.error("Structured chain failed after %s attempts: %s", attempts, type(last_error).__name__)
    raise ContentGenerationError(
        f"Structured generation failed: {last_error}",
        user_message="We could not prepare this response. Please try again.",
    )


def format_history(messages: list[dict[str, Any]], limit: int = 6) -> str:
    """Compact, role-labelled history for the conversation prompt."""
    recent = messages[-limit:] if limit else messages
    lines: list[str] = []
    for message in recent:
        role = "Student" if message.get("role") == "user" else "Tutor"
        content = str(message.get("content", "")).strip().replace("\n", " ")
        if content:
            lines.append(f"{role}: {content}")
    return "\n".join(lines) if lines else "(This is the first turn.)"
