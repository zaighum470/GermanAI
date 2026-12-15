"""Probe which PostgREST tables exist on the configured Supabase project."""
import httpx
import pathlib

env = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')
url = env["SUPABASE_URL"]
key = env["SUPABASE_ANON_KEY"]
for table in [
    "profiles",
    "cefr_levels",
    "modules",
    "lessons",
    "grammar_topics",
    "vocabulary",
    "student_preferences",
    "learning_streaks",
    "daily_activity",
    "lesson_progress",
]:
    r = httpx.get(
        f"{url}/rest/v1/{table}?select=*&limit=1",
        headers={"apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json"},
        timeout=20,
    )
    print(table, r.status_code, str(r.text)[:140])
