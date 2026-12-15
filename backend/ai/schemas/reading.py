"""Structured output for reading exercises."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GlossaryEntry(BaseModel):
    german: str
    english: str
    urdu: str = ""


class ReadingQuestion(BaseModel):
    prompt: str = Field(description="Question about the passage, normally in German.")
    options: list[str] = Field(default_factory=list, description="3-4 options for multiple choice.")
    correct_answer: str
    explanation: str = ""
    question_type: Literal["multiple_choice", "true_false"] = "multiple_choice"


class ReadingExercise(BaseModel):
    title: str
    level: Literal["A1", "A2"]
    passage: str = Field(description="Age-appropriate German passage at the requested level.")
    glossary: list[GlossaryEntry] = Field(default_factory=list)
    questions: list[ReadingQuestion] = Field(default_factory=list, description="3-6 questions.")
