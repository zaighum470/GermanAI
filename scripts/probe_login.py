"""End-to-end probe: sign up a disposable user, then load the student context."""
import pathlib
import time

import supabase

ROOT = pathlib.Path(__file__).resolve().parents[1]
env = {}
for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')

url = env["SUPABASE_URL"]
anon = env["SUPABASE_ANON_KEY"]
email = "probe-%d@example.com" % int(time.time())

client = supabase.create_client(url, anon)
resp = client.auth.sign_up(
    {
        "email": email,
        "password": "Passw0rd123",
        "options": {
            "data": {"full_name": "Probe User"},
            "email_redirect_to": "https://germanai.streamlit.app",
        },
    }
)
session = getattr(resp, "session", None)
if session is None:
    print("sign-up needs email confirmation")
else:
    token = session.access_token
    user_client = supabase.create_client(url, anon)
    user_client.postgrest.auth(token)
    try:
        from backend.database.repositories import profiles

        profile = profiles.ensure_profile(user_client, session.user.id, email)
        print("profile:", profile)
        prefs = profiles.ensure_preferences(user_client, session.user.id)
        print("prefs:", prefs)
        streak = profiles.ensure_streak(user_client, session.user.id)
        print("streak ok")
        print("Context loaded for user:", session.user.id)
    except Exception:
        import traceback

        traceback.print_exc()
