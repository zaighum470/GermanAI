"""Run guard.load_student_context + save_onboarding against the live project.

Streamlit's session_state is replaced with a plain dict so the guard can be
exercised outside the UI, using the confirmed probe user's real JWT.
"""

from __future__ import annotations

import json
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

tokens = json.loads((ROOT / "scripts" / ".probe_tokens.json").read_text(encoding="utf-8"))

fake_streamlit = types.ModuleType("streamlit")
fake_streamlit.session_state = {
    "ga_session": {
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
        "expires_at": 9999999999,
        "user_id": tokens["user_id"],
        "email": tokens["email"],
    }
}
sys.modules["streamlit"] = fake_streamlit

from backend.auth import guard  # noqa: E402

context = guard.load_student_context()
print("context OK:", context.email, context.preferences["current_level_code"], context.streak["current_streak"])
print("onboarding_completed:", context.onboarding_completed)

context = guard.save_onboarding(
    context,
    full_name="Probe Confirmed",
    native_language="english",
    current_level_code="absolute_beginner",
    target_level_code="A2",
    learning_goal="personal_development",
    daily_minutes=15,
    explanation_language="english",
    timezone="UTC",
)
print("save_onboarding OK; completed:", context.onboarding_completed)

updated = guard.save_display_name(context, "Probe Learner")
print("save_display_name OK:", updated.full_name)

updated = guard.save_preferences(updated, daily_minutes=30, explanation_language="both")
print("save_preferences OK:", updated.preferences["daily_minutes"], updated.preferences["explanation_language"])
