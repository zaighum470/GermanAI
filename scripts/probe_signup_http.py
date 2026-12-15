"""Probe the signup endpoint response for a fresh email."""
import pathlib
import time

import httpx

env = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')
url = env["SUPABASE_URL"]
key = env["SUPABASE_ANON_KEY"]
email = "probe-%d@example.com" % int(time.time())
payload = {
    "email": email,
    "password": "Passw0rd123",
    "data": {"full_name": "Probe User"},
}
r = httpx.post(
    f"{url}/auth/v1/signup",
    headers={"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json=payload,
    timeout=20,
)
print(email, r.status_code, r.text[:600])
