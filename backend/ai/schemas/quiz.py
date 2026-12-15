"""Structured output for quiz generation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

QuestionType = Literal[
    "multiple_choice", "true_false", "fill_blank", "short_answer", "translate", "matching"
]


class QuizQuestion(BaseModel):
    question_type: QuestionType
    prompt: str = Field(description="The question or task in German (instructions may be bilingual).")
    options: list[str] = Field(
        default_factory=list,
        description="Answer options for multiple_choice/true_false; empty otherwise.",
    )
    correct_answer: str = Field(
        description="Correct answer. For alternatives use 'answer one | answer two'."
    )
    explanation: str = Field(default="", description="Short explanation shown after grading.")
    points: int = Field(default=1, ge=1, le=10)


class QuizSet(BaseModel):
    title: str
    instructions: str = Field(default="", description="One or two sentences of instructions.")
    level: Literal["A1", "A2"]
    questions: list[QuizQuestion] = Field(default_factory=list, description="Between 3 and 10 questions.")

    def normalised(self) -> "QuizSet":
        """Make generated questions UI-safe (unique options, sane types)."""
        cleaned: list[QuizQuestion] = []
        for question in self.questions:
            options = [option.strip() for option in question.options if str(option).strip()]
            if question.question_type == "true_false" and not options:
                options = ["Richtig", "Falsch"]
            if question.question_type == "multiple_choice" and len(options) < 2:
                continue
            seen: set[str] = set()
            unique_options = [
                option for option in options if not (option.lower() in seen or seen.add(option.lower()))
            ]
            cleaned.append(question.model_copy(update={"options": unique_options}))
        return self.model_copy(update={"questions": cleaned})
