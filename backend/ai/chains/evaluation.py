"""Chain 9 — open-ended answer evaluation."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import evaluation as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.evaluation import AnswerEvaluation
from config import Settings


def build_evaluation_chain(settings: Settings):
    llm = build_chat_model(
        settings, fast=True, temperature=0.0, max_tokens=900
    ).with_structured_output(AnswerEvaluation)
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def evaluate_answer(
    settings: Settings,
    *,
    level: str,
    question: str,
    rubric: str,
    answer: str,
    points: int = 1,
    language: str = "english",
) -> AnswerEvaluation:
    chain = build_evaluation_chain(settings)
    inputs = {
        "level": level,
        "question": question,
        "rubric": rubric or "(Any accurate answer.)",
        "answer": answer.strip(),
        "points": max(1, int(points)),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
    }
    return invoke_structured(chain, inputs, AnswerEvaluation)
