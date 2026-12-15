"""Authentication guard, onboarding and student context."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from supabase import Client

from backend.auth.session import SessionTokens, get_user_client
from backend.database.repositories import profiles
from backend.utils.errors import AuthenticationError, ValidationError
from backend.utils.validation import (
    clean_text,
    validate_choice,
    validate_timezone,
)
from config import Settings, get_settings

CURRENT_LEVELS = ("absolute_beginner", "A1", "A2")
TARGET_LEVELS = ("A1", "A2")
NATIVE_LANGUAGES = ("english", "urdu", "other")
LEARNING_GOALS = ("study", "work", "immigration", "goethe_exam", "personal_development")
DAILY_MINUTES = (15, 30, 45, 60)
EXPLANATION_LANGUAGES = ("english", "urdu", "both")


@dataclass(frozen=True)
class StudentContext:
    client: Client
    tokens: SessionTokens
    profile: dict[str, Any]
    preferences: dict[str, Any]
    streak: dict[str, Any]

    @property
    def user_id(self) -> str:
        return self.tokens.user_id

    @property
    def email(self) -> str:
        return self.tokens.email or str(self.profile.get("email", ""))

    @property
    def full_name(self) -> str:
        return str(self.profile.get("full_name", "") or "").strip()

    @property
    def display_name(self) -> str:
        return self.full_name.split()[0] if self.full_name else "there"

    @property
    def explanation_language(self) -> str:
        return str(self.preferences.get("explanation_language", "english"))

    @property
    def onboarding_completed(self) -> bool:
        return bool(self.profile.get("onboarding_completed"))

    @property
    def effective_level(self) -> str:
        """Curriculum level to use: absolute beginners start at A1."""
        level = str(self.preferences.get("current_level_code", "absolute_beginner"))
        return "A1" if level == "absolute_beginner" else level


def load_student_context(settings: Settings | None = None) -> StudentContext:
    """Load the authenticated student; raise if the session is invalid."""
    resolved = settings or get_settings()
    client, tokens = get_user_client(resolved)
    profile = profiles.ensure_profile(client, tokens.user_id, tokens.email)
    preferences = profiles.ensure_preferences(client, tokens.user_id)
    streak = profiles.ensure_streak(client, tokens.user_id)
    return StudentContext(
        client=client,
        tokens=tokens,
        profile=profile,
        preferences=preferences,
        streak=streak,
    )


def save_onboarding(
    context: StudentContext,
    *,
    full_name: str,
    native_language: str,
    current_level_code: str,
    target_level_code: str,
    learning_goal: str,
    daily_minutes: int,
    explanation_language: str,
    timezone: str,
) -> StudentContext:
    name = clean_text(full_name, max_length=120, field="Full name", allow_empty=False)
    native = validate_choice(native_language, NATIVE_LANGUAGES, field="native language")
    current = validate_choice(current_level_code, CURRENT_LEVELS, field="current level")
    target = validate_choice(target_level_code, TARGET_LEVELS, field="target level")
    goal = validate_choice(learning_goal, LEARNING_GOALS, field="learning goal")
    explanation = validate_choice(
        explanation_language, EXPLANATION_LANGUAGES, field="explanation language"
    )
    tz = validate_timezone(timezone)
    minutes = int(daily_minutes)
    if minutes not in DAILY_MINUTES:
        raise ValidationError(
            "Daily minutes must be 15, 30, 45 or 60.",
            user_message="Please choose a daily study time of 15, 30, 45 or 60 minutes.",
        )
    if CURRENT_LEVELS.index(current) > TARGET_LEVELS.index(target) + 1:
        raise ValidationError("Target level must be above the current level.")

    profiles.update_profile(
        context.client,
        context.user_id,
        full_name=name,
        onboarding_completed=True,
    )
    profiles.update_preferences(
        context.client,
        context.user_id,
        native_language=native,
        current_level_code=current,
        target_level_code=target,
        learning_goal=goal,
        daily_minutes=minutes,
        explanation_language=explanation,
        timezone=tz,
    )
    return load_student_context()


def save_preferences(
    context: StudentContext,
    *,
    native_language: str | None = None,
    current_level_code: str | None = None,
    target_level_code: str | None = None,
    learning_goal: str | None = None,
    daily_minutes: int | None = None,
    explanation_language: str | None = None,
    timezone: str | None = None,
) -> StudentContext:
    payload: dict[str, Any] = {}
    if native_language is not None:
        payload["native_language"] = validate_choice(
            native_language, NATIVE_LANGUAGES, field="native language"
        )
    if current_level_code is not None:
        payload["current_level_code"] = validate_choice(
            current_level_code, CURRENT_LEVELS, field="current level"
        )
    if target_level_code is not None:
        payload["target_level_code"] = validate_choice(
            target_level_code, TARGET_LEVELS, field="target level"
        )
    if learning_goal is not None:
        payload["learning_goal"] = validate_choice(
            learning_goal, LEARNING_GOALS, field="learning goal"
        )
    if daily_minutes is not None:
        minutes = int(daily_minutes)
        if minutes not in DAILY_MINUTES:
            raise ValidationError("Invalid daily minutes.")
        payload["daily_minutes"] = minutes
    if explanation_language is not None:
        payload["explanation_language"] = validate_choice(
            explanation_language, EXPLANATION_LANGUAGES, field="explanation language"
        )
    if timezone is not None:
        payload["timezone"] = validate_timezone(timezone)
    if payload:
        profiles.update_preferences(context.client, context.user_id, **payload)
    return load_student_context()


def save_display_name(context: StudentContext, full_name: str) -> StudentContext:
    name = clean_text(full_name, max_length=120, field="Full name", allow_empty=False)
    profiles.update_profile(context.client, context.user_id, full_name=name)
    return load_student_context()


def require_context(settings: Settings | None = None) -> StudentContext:
    """Guard used by every authenticated page."""
    context = load_student_context(settings)
    if not context.onboarding_completed:
        raise AuthenticationError(
            "Onboarding is incomplete.",
            user_message="Please finish setting up your learning plan first.",
        )
    return context
