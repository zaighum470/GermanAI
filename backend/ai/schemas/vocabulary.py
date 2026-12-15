"""Structured output for vocabulary generation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class VocabularyItem(BaseModel):
    german_word: str
    article: Literal["der", "die", "das"] | None = Field(
        default=None, description="Definite article for nouns only."
    )
    plural_form: str | None = Field(default=None, description="Plural form for nouns, else null.")
    part_of_speech: Literal[
        "noun", "verb", "adjective", "adverb", "phrase", "pronoun",
        "preposition", "conjunction", "number", "other",
    ] = "noun"
    english_meaning: str
    urdu_meaning: str
    example_sentence: str = Field(description="Natural German sentence using the word.")
    example_translation_en: str
    example_translation_ur: str = ""


class VocabularySet(BaseModel):
    category: str
    level: Literal["A1", "A2"]
    items: list[VocabularyItem] = Field(default_factory=list, description="Between 4 and 12 items.")
