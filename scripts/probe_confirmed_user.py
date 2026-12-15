"""Create a confirmed Supabase user via a disposable inbox, then probe RLS.

This reproduces the post-sign-in startup path (profile / preferences / streak)
against the real project using only the anon key, exactly like the app.
"""

from __future__ import annotations

import pathlib
import re
import time
from urllib.parse import unquote, urlparse

import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
env: dict[str, str] = {}
for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')

SUPABASE_URL = env["SUPABASE_URL"]
ANON = env["SUPABASE_ANON_KEY"]
MAIL_API = "https://api.mail.tm"


def make_inbox(client: httpx.Client) -> tuple[str, str]:
    domains = client.get(f"{MAIL_API}/domains").json()["hydra:member"]
    domain = domains[0]["domain"]
    address = f"ga-probe-{int(time.time())}@{domain}"
    password = "Mailbox123!"
    r = client.post(f"{MAIL_API}/accounts", json={"address": address, "password": password})
    r.raise_for_status()
    token = client.post(f"{MAIL_API}/token", json={"address": address, "password": password})
    token.raise_for_status()
    return address, token.json()["token"]


def wait_for_confirm_link(client: httpx.Client, mail_token: str, timeout: int = 150) -> str:
    headers = {"Authorization": f"Bearer {mail_token}"}
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = client.get(f"{MAIL_API}/messages", headers=headers)
        r.raise_for_status()
        messages = r.json()["hydra:member"]
        for msg in messages:
            detail = client.get(f"{MAIL_API}/messages/{msg['id']}", headers=headers).json()
            body = " ".join(
                part if isinstance(part, str) else str(part)
                for part in (detail.get("text"), detail.get("html"))
                if part
            )
            found = re.findall(r"https?://[^\s\"'<>]+/auth/v1/verify[^\s\"'<>]*", body)
            if found:
                return found[0].replace("&amp;", "&")
        time.sleep(5)
    raise TimeoutError("No confirmation email arrived")


def main() -> None:
    client = httpx.Client(timeout=30, follow_redirects=False)
    address, mail_token = make_inbox(client)
    print("inbox:", address)

    signup = client.post(
        f"{SUPABASE_URL}/auth/v1/signup",
        headers={"apikey": ANON, "Content-Type": "application/json"},
        json={"email": address, "password": "Passw0rd123", "data": {"full_name": "Probe Confirmed"}},
    )
    print("signup:", signup.status_code)

    link = wait_for_confirm_link(client, mail_token)
    print("confirm link found:", link[:110], "...")

    verify = client.get(link)
    location = verify.headers.get("location", "")
    print("verify:", verify.status_code, "->", location[:140], "...")

    tokens: dict[str, str] = {}
    for source in (location, verify.text):
        for key in ("access_token", "refresh_token"):
            match = re.search(rf"{key}=([^&#\s]+)", source)
            if match:
                tokens[key] = unquote(match.group(1))
        if tokens.get("access_token"):
            break
    if not tokens.get("access_token"):
        print("NO TOKENS. Body:", verify.text[:400])
        return

    access = tokens["access_token"]
    print("got access token:", access[:24], "...")

    api = {"apikey": ANON, "Authorization": f"Bearer {access}"}
    whoami = client.get(f"{SUPABASE_URL}/auth/v1/user", headers=api)
    user = whoami.json()
    print("user:", whoami.status_code, user.get("id"), user.get("email"), "verified:", user.get("email_verified"))

    user_id = user.get("id", "")
    for table, query in [
        ("profiles", f"id=eq.{user_id}&select=*"),
        ("student_preferences", f"user_id=eq.{user_id}&select=*"),
        ("learning_streaks", f"user_id=eq.{user_id}&select=*"),
        ("cefr_levels", "select=code&limit=1"),
        ("modules", "select=id&limit=1"),
        ("lessons", "select=id&limit=1"),
        ("vocabulary", "select=id&limit=1"),
        ("grammar_topics", "select=id&limit=1"),
    ]:
        r = client.get(f"{SUPABASE_URL}/rest/v1/{table}?{query}", headers=api)
        print(f"{table}: {r.status_code} {r.text[:220]}")

    (ROOT / "scripts" / ".probe_tokens.json").write_text(
        f'{{"email": "{address}", "access_token": "{access}", '
        f'"refresh_token": "{tokens.get("refresh_token", "")}", "user_id": "{user_id}"}}',
        encoding="utf-8",
    )
    print("tokens saved to scripts/.probe_tokens.json")


if __name__ == "__main__":
    main()
