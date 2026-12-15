"""Timezone-aware date helpers used by streaks, activity charts and reports."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def tzinfo(name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        return ZoneInfo("UTC")


def local_now(name: str | None = None) -> datetime:
    return utc_now().astimezone(tzinfo(name))


def local_today(name: str | None = None) -> date:
    return local_now(name).date()


def last_n_days(n: int, *, end: date | None = None) -> list[date]:
    finish = end or date.today()
    return [finish - timedelta(days=offset) for offset in range(n - 1, -1, -1)]


def parse_date(value: str | date | None) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def humanise_minutes(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes} min"
    hours, remainder = divmod(minutes, 60)
    return f"{hours} h {remainder} min" if remainder else f"{hours} h"
