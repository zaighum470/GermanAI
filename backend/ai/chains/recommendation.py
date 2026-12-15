"""Chain 8 — personal study plan."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from backend.ai.chains.base import invoke_structured
from backend.ai.llm import build_chat_model
from backend.ai.prompts import recommendation as prompts
from backend.ai.prompts.common import LANGUAGE_NAMES
from backend.ai.schemas.recommendation import StudyPlan
from config import Settings


def build_recommendation_chain(settings: Settings):
    llm = build_chat_model(
        settings, fast=True, temperature=0.3, max_tokens=1000
    ).with_structured_output(StudyPlan)
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.SYSTEM), ("human", prompts.USER)]
    )
    return prompt | llm


def build_study_plan(
    settings: Settings,
    *,
    level: str,
    target: str,
    daily_minutes: int,
    goal: str,
    language: str,
    streak: int,
    lessons_completed: int,
    vocab_due: int,
    vocab_learned: int,
    quiz_average: float,
    weak_topics: list[str],
    recent_activity: str,
) -> StudyPlan:
    chain = build_recommendation_chain(settings)
    inputs = {
        "level": level,
        "target": target,
        "daily_minutes": daily_minutes,
        "goal": goal.replace("_", " "),
        "language": LANGUAGE_NAMES.get(language, "English"),
        "streak": streak,
        "lessons_completed": lessons_completed,
        "vocab_due": vocab_due,
        "vocab_learned": vocab_learned,
        "quiz_average": f"{quiz_average:.0f}%" if quiz_average else "no quizzes yet",
        "weak_topics": ", ".join(weak_topics) if weak_topics else "not enough data yet",
        "recent_activity": recent_activity or "no recorded activity yet",
    }
    return invoke_structured(chain, inputs, StudyPlan)
