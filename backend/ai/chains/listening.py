"""Chain 7 — listening exercise."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import listening as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.listening import ListeningExercise
from config import Settings


def build_listening_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.5, max_tokens=1800).with_structured_output(
        ListeningExercise
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def generate_listening(
    settings: Settings,
    *,
    level: str,
    theme: str,
    count: int = 4,
    language: str = "english",
    context: str = "",
) -> ListeningExercise:
    chain = build_listening_chain(settings)
    inputs = {
        "level": level,
        "theme": theme,
        "count": max(3, min(6, int(count))),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
        "context": context,
    }
    return invoke_structured(chain, inputs, ListeningExercise)
