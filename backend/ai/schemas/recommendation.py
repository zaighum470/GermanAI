"""Structured output for the personal study-plan recommendation."""

from __future__ import annotations

from pydantic import BaseModel, Field


class NextAction(BaseModel):
    title: str = Field(description="Action title, e.g. 'Revise A1 articles'.")
    why: str = Field(description="Why this matters now, based on the student's data.")
    action: str = Field(description="Concrete instruction the student can follow in the app.")
    minutes: int = Field(default=15, ge=5, le=60)
    page: str = Field(
        default="dashboard",
        description="Suggested app area: dashboard, learning_path, grammar, vocabulary, conversation, speaking, listening, reading, writing, quizzes, tutor, progress.",
    )


class StudyPlan(BaseModel):
    headline: str = Field(description="Short encouraging headline.")
    actions: list[NextAction] = Field(default_factory=list, description="2-4 prioritised actions.")
    encouragement: str = Field(default="", description="One motivating sentence, no clichés.")
