"""Exercise the app repository layer + RPCs with a real confirmed JWT."""

from __future__ import annotations

import json
import pathlib
import sys

import supabase

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
env: dict[str, str] = {}
for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')

tokens = json.loads((ROOT / "scripts" / ".probe_tokens.json").read_text(encoding="utf-8"))
client = supabase.create_client(env["SUPABASE_URL"], env["SUPABASE_ANON_KEY"])
client.postgrest.auth(tokens["access_token"])

from backend.database.repositories import profiles

steps = []

def step(name, fn):
    try:
        result = fn()
        print(f"OK   {name}: {str(result)[:180]}")
        steps.append((name, True, None))
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL {name}: {type(exc).__name__}: {str(exc)[:400]}")
        steps.append((name, False, f"{type(exc).__name__}: {exc}"))

uid = tokens["user_id"]
step("get_profile", lambda: profiles.get_profile(client, uid))
step("ensure_profile", lambda: profiles.ensure_profile(client, uid, tokens["email"]))
step("ensure_preferences", lambda: profiles.ensure_preferences(client, uid))
step("ensure_streak", lambda: profiles.ensure_streak(client, uid))
step("update_profile(onboarding)", lambda: profiles.update_profile(client, uid, full_name="Probe Confirmed", onboarding_completed=True))
step(
    "update_preferences(onboarding)",
    lambda: profiles.update_preferences(
        client,
        uid,
        native_language="english",
        current_level_code="absolute_beginner",
        target_level_code="A2",
        learning_goal="personal_development",
        daily_minutes=15,
        explanation_language="english",
        timezone="UTC",
    ),
)

def rpc_activity():
    return client.rpc(
        "record_study_activity",
        {"p_minutes": 5, "p_xp": 10, "p_lessons": 0, "p_quizzes": 0, "p_vocabulary": 0},
    ).execute().data

def rpc_achievements():
    return client.rpc("refresh_achievements", {}).execute().data

step("rpc record_study_activity", rpc_activity)
step("rpc refresh_achievements", rpc_achievements)

def select_table(table, limit=3):
    return client.table(table).select("*").limit(limit).execute().data

for table in (
    "profiles",
    "student_preferences",
    "learning_streaks",
    "daily_activity",
    "achievements",
    "lesson_progress",
    "student_vocabulary",
    "vocabulary_reviews",
    "conversations",
    "conversation_messages",
    "quiz_attempts",
    "quiz_questions",
    "quiz_answers",
    "writing_submissions",
    "speaking_attempts",
    "listening_attempts",
    "reading_attempts",
):
    step(f"select {table}", lambda t=table: select_table(t))

print("\nFAILURES:")
for name, ok, err in steps:
    if not ok:
        print(" -", name, "->", err)

if not any(not ok for _, ok, _ in steps):
    print("none")
