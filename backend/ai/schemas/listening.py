"""Structured output for listening exercises."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ListeningQuestion(BaseModel):
    prompt: str
    options: list[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str = ""
    question_type: Literal["multiple_choice", "true_false"] = "multiple_choice"


class ListeningExercise(BaseModel):
    title: str
    level: Literal["A1", "A2"]
    transcript: str = Field(description="The exact German audio script; spoken at a natural pace.")
    tts_script: str = Field(
        default="", description="Optional variant for text-to-speech; usually the transcript."
    )
    questions: list[ListeningQuestion] = Field(default_factory=list, description="3-6 questions.")
