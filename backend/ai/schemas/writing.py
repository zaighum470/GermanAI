"""Structured output for writing evaluation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class WritingMistake(BaseModel):
    original: str = Field(description="Incorrect fragment from the student text.")
    correction: str = Field(description="Corrected fragment.")
    type: Literal[
        "grammar", "spelling", "word_order", "vocabulary", "punctuation", "register", "other"
    ] = "grammar"
    explanation_en: str
    explanation_ur: str = ""


class VocabularySuggestion(BaseModel):
    german: str
    english: str
    urdu: str = ""
    reason: str = Field(default="", description="Why it improves this text.")


class WritingEvaluation(BaseModel):
    corrected_text: str = Field(description="The student's text with minimal corrections applied.")
    mistakes: list[WritingMistake] = Field(default_factory=list)
    improved_text: str = Field(description="A more natural, level-appropriate version.")
    vocabulary_suggestions: list[VocabularySuggestion] = Field(default_factory=list)
    cefr_estimate: Literal["below A1", "A1", "A2", "B1"] = Field(
        description="Estimated CEFR level of the submitted text."
    )
    score: int = Field(ge=0, le=100, description="Fair holistic score for the level.")
    strengths_en: str = Field(description="2-3 genuine strengths.")
    next_steps_en: str = Field(description="2-3 concrete next steps.")
    teacher_note_en: str = Field(default="", description="One encouraging sentence.")
