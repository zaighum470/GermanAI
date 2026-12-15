"""Chain 5 — quiz generation."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import quiz as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.quiz import QuizSet
from config import Settings


def build_quiz_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.4, max_tokens=2800).with_structured_output(
        QuizSet
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def generate_quiz(
    settings: Settings,
    *,
    level: str,
    quiz_type: str,
    category: str = "mixed",
    count: int = 5,
    language: str = "english",
    context: str = "",
) -> QuizSet:
    chain = build_quiz_chain(settings)
    inputs = {
        "level": level,
        "quiz_type": quiz_type.replace("_", " "),
        "category": category or "mixed",
        "count": max(3, min(10, int(count))),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
        "context": context,
    }
    result = invoke_structured(chain, inputs, QuizSet)
    result = result.normalised()
    if not result.questions:
        raise ValueError("The generated quiz contained no usable questions.")
    return result
