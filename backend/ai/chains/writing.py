"""Chain 4 — writing evaluation."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import writing as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction
from backend.ai.schemas.writing import WritingEvaluation
from backend.utils.validation import count_words
from config import Settings


def build_writing_chain(settings: Settings):
    llm = build_chat_model(settings, temperature=0.2, max_tokens=2600).with_structured_output(
        WritingEvaluation
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def evaluate_writing(
    settings: Settings,
    *,
    level: str,
    text: str,
    task_type: str,
    task_prompt: str = "",
    language: str = "english",
) -> WritingEvaluation:
    chain = build_writing_chain(settings)
    inputs = {
        "level": level,
        "task_type": task_type,
        "prompt": task_prompt or "(Free writing practice.)",
        "word_count": count_words(text),
        "text": text.strip(),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "language_note": language_instruction(language),
    }
    evaluation = invoke_structured(chain, inputs, WritingEvaluation)
    return evaluation.model_copy(update={"score": max(0, min(100, int(evaluation.score)))})
