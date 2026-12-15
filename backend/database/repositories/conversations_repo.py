"""Conversation threads and messages."""

from __future__ import annotations

from typing import Any

from supabase import Client

from backend.database.repositories.common import execute, execute_one, now_iso


def list_conversations(
    client: Client,
    user_id: str,
    *,
    conversation_type: str | None = None,
    limit: int = 30,
) -> list[dict[str, Any]]:
    query = (
        client.table("conversations")
        .select("*")
        .eq("user_id", user_id)
        .order("updated_at", desc=True)
        .limit(limit)
    )
    if conversation_type:
        query = query.eq("conversation_type", conversation_type)
    return execute(query)


def get_conversation(client: Client, user_id: str, conversation_id: str) -> dict[str, Any] | None:
    return execute_one(
        client.table("conversations")
        .select("*")
        .eq("id", conversation_id)
        .eq("user_id", user_id)
        .limit(1)
    )


def create_conversation(
    client: Client,
    *,
    user_id: str,
    conversation_type: str,
    level_code: str,
    title: str,
    scenario_slug: str | None = None,
) -> dict[str, Any]:
    data = execute(
        client.table("conversations").insert(
            {
                "user_id": user_id,
                "conversation_type": conversation_type,
                "level_code": level_code,
                "scenario_slug": scenario_slug,
                "title": title[:160],
                "last_message_at": now_iso(),
            }
        )
    )
    if not data:
        raise RuntimeError("Conversation could not be created.")
    return data[0]


def update_conversation(
    client: Client,
    user_id: str,
    conversation_id: str,
    **fields: Any,
) -> dict[str, Any] | None:
    allowed = {"title", "summary", "status", "last_message_at"}
    payload = {key: value for key, value in fields.items() if key in allowed}
    if not payload:
        return get_conversation(client, user_id, conversation_id)
    data = execute(
        client.table("conversations")
        .update(payload)
        .eq("id", conversation_id)
        .eq("user_id", user_id)
    )
    return data[0] if data else None


def list_messages(
    client: Client,
    user_id: str,
    conversation_id: str,
    limit: int = 200,
) -> list[dict[str, Any]]:
    data = execute(
        client.table("conversation_messages")
        .select("*")
        .eq("conversation_id", conversation_id)
        .eq("user_id", user_id)
        .order("created_at")
        .limit(limit)
    )
    return sorted(data, key=lambda item: str(item.get("created_at", "")))


def add_message(
    client: Client,
    *,
    user_id: str,
    conversation_id: str,
    role: str,
    content: str,
    corrections: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    data = execute(
        client.table("conversation_messages").insert(
            {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "role": role,
                "content": content,
                "corrections": corrections or [],
            }
        )
    )
    if not data:
        raise RuntimeError("Message could not be stored.")
    return data[0]
