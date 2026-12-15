"""Chain 2 — vocabulary generation."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import vocabulary as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.vocabulary import VocabularySet
from config import Settings


def build_vocabulary_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.4, max_tokens=2200).with_structured_output(
        VocabularySet
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def generate_vocabulary(
    settings: Settings,
    *,
    level: str,
    category: str,
    count: int = 8,
    language: str = "english",
    context: str = "",
) -> VocabularySet:
    chain = build_vocabulary_chain(settings)
    inputs = {
        "level": level,
        "category": category,
        "count": max(4, min(12, int(count))),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
        "context": context,
    }
    result = invoke_structured(chain, inputs, VocabularySet)
    return result.model_copy(update={"items": result.items[:12]})
