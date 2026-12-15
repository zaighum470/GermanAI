"""List Groq models available to the configured key."""

from __future__ import annotations

import pathlib

import httpx

env: dict[str, str] = {}
for line in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"')

response = httpx.get(
    "https://api.groq.com/openai/v1/models",
    headers={"Authorization": f"Bearer {env['GROQ_API_KEY']}"},
    timeout=30,
)
print("status", response.status_code)
if response.status_code == 200:
    for model in sorted(item["id"] for item in response.json().get("data", [])):
        print(model)
else:
    print(response.text[:500])
