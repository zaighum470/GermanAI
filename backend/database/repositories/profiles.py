"""Profile, preferences and streak persistence."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.database.repositories.common import execute, execute_one
from backend.utils.errors import DatabaseError

PROFILE_FIELDS = {"full_name", "onboarding_completed"}
PREFERENCE_FIELDS = {
    "native_language",
    "current_level_code",
    "target_level_code",
    "learning_goal",
    "daily_minutes",
    "explanation_language",
    "timezone",
}


def get_profile(client: Client, user_id: str) -> dict[str, Any] | None:
    return execute_one(client.table("profiles").select("*").eq("id", user_id).limit(1))


def ensure_profile(
    client: Client,
    user_id: str,
    email: str,
    full_name: str = "",
) -> dict[str, Any]:
    """Return the profile, creating it if the auth trigger was not installed."""
    profile = get_profile(client, user_id)
    if profile:
        return profile
    try:
        execute(
            client.table("profiles").insert(
                {"id": user_id, "email": email or "", "full_name": (full_name or "")[:120]}
            )
        )
    except DatabaseError:
        # A concurrent request may have created it; fall through to the select.
        logger_profile = get_profile(client, user_id)
        if logger_profile:
            return logger_profile
        raise
    created = get_profile(client, user_id)
    if not created:
        raise DatabaseError("Profile could not be created.")
    return created


def update_profile(client: Client, user_id: str, **fields: Any) -> dict[str, Any] | None:
    payload = {key: value for key, value in fields.items() if key in PROFILE_FIELDS}
    if not payload:
        return get_profile(client, user_id)
    data = execute(client.table("profiles").update(payload).eq("id", user_id))
    return data[0] if data else get_profile(client, user_id)


def get_preferences(client: Client, user_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("student_preferences").select("*").eq("user_id", user_id).limit(1)
    )


def ensure_preferences(client: Client, user_id: str) -> dict[str, Any]:
    preferences = get_preferences(client, user_id)
    if preferences:
        return preferences
    execute(client.table("student_preferences").insert({"user_id": user_id}))
    created = get_preferences(client, user_id)
    if not created:
        raise DatabaseError("Student preferences could not be created.")
    return created


def update_preferences(client: Client, user_id: str, **fields: Any) -> dict[str, Any] | None:
    payload = {key: value for key, value in fields.items() if key in PREFERENCE_FIELDS}
    if not payload:
        return get_preferences(client, user_id)
    data = execute(
        client.table("student_preferences").update(payload).eq("user_id", user_id)
    )
    return data[0] if data else get_preferences(client, user_id)


def get_streak(client: Client, user_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("learning_streaks").select("*").eq("user_id", user_id).limit(1)
    )


def ensure_streak(client: Client, user_id: str) -> dict[str, Any]:
    streak = get_streak(client, user_id)
    if streak:
        return streak
    execute(client.table("learning_streaks").insert({"user_id": user_id}))
    created = get_streak(client, user_id)
    if not created:
        raise DatabaseError("Learning streak could not be created.")
    return created
