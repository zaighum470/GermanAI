"""Conversation scenarios and AI role-play persistence."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.database.repositories import conversations_repo
from backend.services import activity_service, content_library
from backend.utils.errors import NotFoundError
from backend.utils.logging import get_logger

logger = get_logger(__name__)
SUMMARY_EVERY_MESSAGES = 12


def list_conversations(context: StudentContext, *, conversation_type: str | None = None) -> list[dict[str, Any]]:
    return conversations_repo.list_conversations(
        context.client, context.user_id, conversation_type=conversation_type
    )


def get_conversation(context: StudentContext, conversation_id: str) -> dict[str, Any]:
    conversation = conversations_repo.get_conversation(
        context.client, context.user_id, conversation_id
    )
    if not conversation:
        raise NotFoundError("Conversation not found.")
    return conversation


def messages(context: StudentContext, conversation_id: str) -> list[dict[str, Any]]:
    return conversations_repo.list_messages(context.client, context.user_id, conversation_id)


def start_scenario(context: StudentContext, scenario: dict[str, Any], level: str) -> dict[str, Any]:
    conversation = conversations_repo.create_conversation(
        context.client,
        user_id=context.user_id,
        conversation_type="scenario",
        level_code=level,
        title=str(scenario.get("title") or "Conversation"),
        scenario_slug=str(scenario.get("slug") or ""),
    )
    opener = str(scenario.get("starter") or "").strip()
    if opener:
        conversations_repo.add_message(
            context.client,
            user_id=context.user_id,
            conversation_id=str(conversation["id"]),
            role="assistant",
            content=opener,
        )
    return conversation


def start_tutor(context: StudentContext, level: str) -> dict[str, Any]:
    conversation = conversations_repo.create_conversation(
        context.client,
        user_id=context.user_id,
        conversation_type="tutor",
        level_code=level,
        title="Personal tutor session",
        scenario_slug="personal_tutor",
    )
    conversations_repo.add_message(
        context.client,
        user_id=context.user_id,
        conversation_id=str(conversation["id"]),
        role="assistant",
        content=(
            "Hallo! Ich bin dein persönlicher Deutsch-Tutor. "
            "Frag mich alles über Grammatik, Wortschatz oder Aussprache."
        ),
    )
    return conversation


def _scenario_description(context: StudentContext, conversation: dict[str, Any], history: list[dict[str, Any]]) -> str:
    if conversation.get("conversation_type") == "tutor":
        return (
            "Personal German tutor. Answer the student's questions about grammar, vocabulary, "
            "pronunciation or exam preparation. Correct German attempts and give short, clear explanations. "
            "You may answer meta-questions in the explanation language, but include German examples."
        )
    slug = str(conversation.get("scenario_slug") or "")
    scenario = content_library.scenario_by_slug(
        str(conversation.get("level_code", "A1")), slug
    )
    if scenario:
        goals = "; ".join(scenario.get("goals") or [])
        return (
            f"{scenario.get('setting', scenario.get('description', ''))} "
            f"Your role: stay in this everyday situation. Goals: {goals}."
        )
    return "Friendly everyday German conversation. Keep the student speaking German."


def send_message(context: StudentContext, conversation_id: str, message: str) -> dict[str, Any]:
    from backend.ai.chains.conversation import reply_to_student
    from config import get_settings

    conversation = get_conversation(context, conversation_id)
    history = messages(context, conversation_id)
    clean = str(message or "").strip()
    if not clean:
        raise NotFoundError("Message is empty.", user_message="Please write a message first.")

    conversations_repo.add_message(
        context.client,
        user_id=context.user_id,
        conversation_id=conversation_id,
        role="user",
        content=clean,
    )

    profile = (
        f"Name: {context.full_name or 'learner'}; level: {conversation.get('level_code')}; "
        f"goal: {context.preferences.get('learning_goal', 'personal development')}; "
        f"explanation language: {context.explanation_language}."
    )
    reply = reply_to_student(
        get_settings(),
        level=str(conversation.get("level_code") or context.effective_level),
        scenario=_scenario_description(context, conversation, history),
        message=clean,
        history=history,
        summary=str(conversation.get("summary") or ""),
        profile=profile,
        language=context.explanation_language,
    )

    stored = conversations_repo.add_message(
        context.client,
        user_id=context.user_id,
        conversation_id=conversation_id,
        role="assistant",
        content=reply.reply_de,
        corrections=[correction.model_dump() for correction in reply.corrections],
    )
    updates: dict[str, Any] = {"last_message_at": stored.get("created_at")}
    if reply.summary_update.strip():
        updates["summary"] = reply.summary_update.strip()[:1200]
    conversations_repo.update_conversation(
        context.client, context.user_id, conversation_id, **updates
    )

    total_messages = len(history) + 2
    if total_messages % SUMMARY_EVERY_MESSAGES == 0:
        _refresh_summary(context, conversation, history + [
            {"role": "user", "content": clean},
            {"role": "assistant", "content": reply.reply_de},
        ])

    activity_service.record(context.client, minutes=3, xp=10)
    return {"reply": reply.model_dump(), "message_id": stored.get("id")}


def _refresh_summary(
    context: StudentContext,
    conversation: dict[str, Any],
    history: list[dict[str, Any]],
) -> None:
    from backend.ai.chains.conversation import reply_to_student
    from config import get_settings

    try:
        summary_reply = reply_to_student(
            get_settings(),
            level=str(conversation.get("level_code") or context.effective_level),
            scenario=_scenario_description(context, conversation, history),
            message="Summarise the conversation so far for your own notes, in English, under 60 words.",
            history=history,
            summary=str(conversation.get("summary") or ""),
            profile="",
            language=context.explanation_language,
            summarise=True,
        )
        if summary_reply.summary_update.strip():
            conversations_repo.update_conversation(
                context.client,
                context.user_id,
                str(conversation["id"]),
                summary=summary_reply.summary_update.strip()[:1200],
            )
    except Exception as exc:  # noqa: BLE001 - optional maintenance
        logger.info("Conversation summary refresh skipped: %s", type(exc).__name__)


def archive(context: StudentContext, conversation_id: str) -> None:
    conversations_repo.update_conversation(
        context.client, context.user_id, conversation_id, status="archived"
    )
