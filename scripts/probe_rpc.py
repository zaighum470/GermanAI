"""Probe whether migration 0003 RPC functions exist on the remote project."""
import pathlib

import httpx

env = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')
url = env["SUPABASE_URL"]
key = env["SUPABASE_ANON_KEY"]
headers = {"apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json", "Content-Type": "application/json"}
for fn in ["record_study_activity", "refresh_achievements"]:
    r = httpx.post(f"{url}/rest/v1/rpc/{fn}", headers=headers, json={}, timeout=20)
    print(fn, r.status_code, r.text[:200])
