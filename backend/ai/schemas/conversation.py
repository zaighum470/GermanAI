"""Structured output for the conversation tutor."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Correction(BaseModel):
    original: str = Field(description="The student's fragment exactly as written.")
    corrected: str = Field(description="The corrected German fragment.")
    explanation_en: str
    explanation_ur: str = ""


class ConversationReply(BaseModel):
    reply_de: str = Field(description="Natural German reply in the role/scenario.")
    translation_en: str = Field(description="English translation of the reply.")
    translation_ur: str = Field(default="", description="Urdu translation of the reply.")
    corrections: list[Correction] = Field(
        default_factory=list, description="Only real errors from the student message; empty if correct."
    )
    grammar_note_en: str = Field(default="", description="One short grammar tip, or empty.")
    grammar_note_ur: str = Field(default="")
    follow_up_de: str = Field(default="", description="A short question that keeps the conversation going.")
    summary_update: str = Field(
        default="",
        description="Only when asked: a compact running summary in English (max 60 words). Otherwise empty.",
    )
    level_fit: Literal["too_hard", "appropriate", "too_easy", ""] = Field(default="")
