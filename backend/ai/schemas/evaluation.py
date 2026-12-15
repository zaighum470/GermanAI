"""Structured output for grading open-ended answers."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AnswerEvaluation(BaseModel):
    verdict: Literal["correct", "partially_correct", "incorrect"]
    score: int = Field(ge=0, le=100, description="Percentage of the available points.")
    feedback_en: str
    feedback_ur: str = ""
    corrected_answer: str = Field(default="", description="A model answer at the student's level.")
