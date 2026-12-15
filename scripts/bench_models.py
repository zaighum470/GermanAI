"""Benchmark Groq chat models + reasoning effort for one grammar chain call."""

from __future__ import annotations

import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from langchain_core.prompts import ChatPromptTemplate  # noqa: E402
from langchain_groq import ChatGroq  # noqa: E402

from backend.ai.prompts import grammar as prompts  # noqa: E402
from backend.ai.prompts.common import LANGUAGE_NAMES, language_instruction  # noqa: E402
from backend.ai.schemas.grammar import GrammarLesson  # noqa: E402
from config import get_settings  # noqa: E402

settings = get_settings()


def run(label: str, model: str, effort: str | None) -> None:
    kwargs: dict = {
        "api_key": settings.require_groq(),
        "model": model,
        "temperature": 0.3,
        "max_tokens": 3000,
        "timeout": 90,
        "max_retries": 0,
    }
    if effort:
        kwargs["reasoning_effort"] = effort
    llm = ChatGroq(**kwargs).with_structured_output(GrammarLesson)
    chain = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    ) | llm
    started = time.perf_counter()
    try:
        lesson = chain.invoke(
            {
                "topic": "Regular verbs in the present tense",
                "level": "A1",
                "language": LANGUAGE_NAMES.get("english", "English"),
                "language_note": language_instruction("english"),
                "context": "Remove -en and add personal endings.",
            }
        )
        elapsed = time.perf_counter() - started
        print(f"{label:28} {elapsed:6.1f}s  {lesson.title[:60]}")
    except Exception as exc:  # noqa: BLE001
        elapsed = time.perf_counter() - started
        print(f"{label:28} {elapsed:6.1f}s  FAIL {type(exc).__name__}: {str(exc)[:160]}")


run("gpt-oss-120b default", "openai/gpt-oss-120b", None)
run("gpt-oss-120b effort=low", "openai/gpt-oss-120b", "low")
run("gpt-oss-20b effort=low", "openai/gpt-oss-20b", "low")
