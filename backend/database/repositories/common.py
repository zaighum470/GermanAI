
"""Shared helpers for Supabase PostgREST queries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.utils.errors import DatabaseError
from backend.utils.logging import get_logger

logger = get_logger(__name__)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def rows(response: Any) -> list[dict[str, Any]]:
    data = getattr(response, "data", None) or []
    if isinstance(data, dict):
        return [data]
    return list(data)


def row(response: Any) -> dict[str, Any] | None:
    data = rows(response)
    return data[0] if data else None


def execute(builder: Any) -> list[dict[str, Any]]:
    """Execute a PostgREST builder, mapping transport errors to DatabaseError."""
    try:
        return rows(builder.execute())

    except Exception as exc:
        logger.exception(
            "Database query failed | Error type: %s | Details: %s",
            type(exc).__name__,
            str(exc),
        )

        raise DatabaseError(
            f"Supabase query failed: {exc}",
            user_message="We could not load your data. Please try again in a moment.",
        ) from exc


def execute_one(builder: Any) -> dict[str, Any] | None:
    data = execute(builder)
    return data[0] if data else None


def count(builder: Any) -> int:
    try:
        response = builder.execute()

    except Exception as exc:
        logger.exception(
            "Database count failed | Error type: %s | Details: %s",
            type(exc).__name__,
            str(exc),
        )

        raise DatabaseError(f"Supabase count failed: {exc}") from exc

    return int(getattr(response, "count", 0) or len(rows(response)))


def first_value(
    data: list[dict[str, Any]],
    key: str,
    default: Any = None,
) -> Any:
    return data[0].get(key, default) if data else default
