"""Fetch the PostgREST OpenAPI spec to see which tables and functions exist."""
import json
import pathlib

import httpx

env = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')
url = env["SUPABASE_URL"]
key = env["SUPABASE_ANON_KEY"]
r = httpx.get(
    f"{url}/openapi",
    headers={"apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json"},
    timeout=20,
)
print(r.status_code)
spec = r.json()
for name, info in sorted(spec.get("paths", {}).items()):
    print("PATH:", name, list(info.keys()))
