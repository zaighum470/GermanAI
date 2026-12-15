"""Chain 3 — conversation tutor."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import format_history, invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import conversation as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.conversation import ConversationReply
from config import Settings


def build_conversation_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.6, max_tokens=1200).with_structured_output(
        ConversationReply
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def reply_to_student(
    settings: Settings,
    *,
    level: str,
    scenario: str,
    message: str,
    history: list[dict],
    summary: str = "",
    profile: str = "",
    language: str = "english",
    summarise: bool = False,
) -> ConversationReply:
    chain = build_conversation_chain(settings)
    prompt_message = "SUMMARISE NOW\n" + message if summarise else message
    inputs = {
        "scenario": scenario,
        "level": level,
        "profile": profile or "Adult learner of German.",
        "summary": summary or "(No summary yet.)",
        "history": format_history(history, limit=6),
        "message": message.strip(),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
    }
    return invoke_structured(chain, inputs, ConversationReply)
