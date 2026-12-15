"""Minimal repro of the profile select returning nothing."""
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
uid = tokens["user_id"]
client = supabase.create_client(env["SUPABASE_URL"], env["SUPABASE_ANON_KEY"])
client.postgrest.auth(tokens["access_token"])

resp = client.table("profiles").select("*").eq("id", uid).limit(1).execute()
print("response type:", type(resp))
print("data:", resp.data)
print("count:", getattr(resp, "count", None))

resp2 = client.table("profiles").select("*").limit(1).execute()
print("no-eq data:", resp2.data)

from backend.database.repositories import profiles

print("get_profile:", profiles.get_profile(client, uid))
