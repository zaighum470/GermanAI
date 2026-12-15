"""Probe auth users and schema state on the configured Supabase project."""
import pathlib

import httpx

env = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')
url = env["SUPABASE_URL"]
key = env["SUPABASE_ANON_KEY"]
headers = {"apikey": key, "Authorization": f"Bearer {key}"}
r = httpx.get(f"{url}/auth/v1/users", headers=headers, timeout=20)
print("users endpoint:", r.status_code, r.text[:400])
