"""Structured output for the grammar-explanation chain."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GrammarRule(BaseModel):
    title: str = Field(description="Short rule name, e.g. 'Regular verb endings'.")
    explanation_en: str = Field(description="Clear English explanation, 1-3 sentences.")
    explanation_ur: str = Field(default="", description="The same explanation in natural Urdu.")


class GrammarExample(BaseModel):
    german: str = Field(description="Correct German example sentence.")
    english: str = Field(description="English translation.")
    urdu: str = Field(default="", description="Urdu translation.")
    note: str = Field(default="", description="Optional short usage note.")


class GrammarMistake(BaseModel):
    wrong: str
    right: str
    why_en: str
    why_ur: str = ""


class GrammarExercise(BaseModel):
    prompt: str = Field(description="Exercise instruction or question.")
    answer: str = Field(description="Correct answer.")
    explanation: str = Field(default="", description="Why the answer is correct.")


class GrammarLesson(BaseModel):
    """A complete, level-appropriate grammar lesson."""

    title: str
    level: Literal["A1", "A2"]
    intro_en: str = Field(description="Friendly 2-4 sentence introduction.")
    intro_ur: str = Field(default="", description="Urdu version of the introduction.")
    objectives: list[str] = Field(default_factory=list, description="3-5 learning objectives.")
    rules: list[GrammarRule] = Field(default_factory=list, description="2-5 core rules.")
    structure: str = Field(default="", description="The sentence pattern/formula, e.g. 'Subject + verb + ...'.")
    examples: list[GrammarExample] = Field(default_factory=list, description="3-6 examples.")
    common_mistakes: list[GrammarMistake] = Field(default_factory=list)
    exercises: list[GrammarExercise] = Field(default_factory=list, description="3-5 practice exercises.")
    summary_en: str = Field(description="2-3 sentence English recap.")
    summary_ur: str = Field(default="", description="Urdu recap.")
