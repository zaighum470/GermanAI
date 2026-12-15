"""Try to sign in with likely existing test accounts."""
import pathlib

import supabase

env = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')
url = env["SUPABASE_URL"]
anon = env["SUPABASE_ANON_KEY"]
client = supabase.create_client(url, anon)
candidates = [
    "test@example.com",
    "student@example.com",
    "demo@example.com",
    "user@example.com",
    "admin@example.com",
    "probe@example.com",
    "learner@example.com",
]
for email in candidates:
    try:
        resp = client.auth.sign_in_with_password({"email": email, "password": "Passw0rd123"})
        session = getattr(resp, "session", None)
        if session:
            print("FOUND", email)
            print(session.access_token[:20])
            break
    except Exception:
        continue
else:
    print("No candidate account found.")
