"""Chain 1 — grammar explanation."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import grammar as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.grammar import GrammarLesson
from config import Settings


def build_grammar_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.3, max_tokens=3000).with_structured_output(
        GrammarLesson
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def explain_grammar(
    settings: Settings,
    *,
    topic: str,
    level: str,
    language: str,
    context: str = "",
) -> GrammarLesson:
    chain = build_grammar_chain(settings)
    inputs = {
        "topic": topic.strip(),
        "level": level,
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
        "context": context,
    }
    return invoke_structured(chain, inputs, GrammarLesson)
