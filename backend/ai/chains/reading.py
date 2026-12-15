"""Chain 6 — reading exercise."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import reading as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.reading import ReadingExercise
from config import Settings


def build_reading_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.6, max_tokens=2200).with_structured_output(
        ReadingExercise
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def generate_reading(
    settings: Settings,
    *,
    level: str,
    theme: str,
    count: int = 4,
    language: str = "english",
    context: str = "",
) -> ReadingExercise:
    chain = build_reading_chain(settings)
    inputs = {
        "level": level,
        "theme": theme,
        "count": max(3, min(6, int(count))),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
        "context": context,
    }
    return invoke_structured(chain, inputs, ReadingExercise)
