"""Prompt templates for open-ended answer evaluation."""

from __future__ import annotations

from backend.ai.prompts.common import LEVEL_RULES, SECURITY_RULES, language_instruction

SYSTEM = """You are a fair German teacher grading one open-ended answer.
Grade the meaning and the language, not the length. Accept valid alternatives.

""" + LEVEL_RULES + """

""" + SECURITY_RULES + """

Grading requirements:
- verdict: correct, partially_correct or incorrect.
- score: percentage of the points available, consistent with the verdict.
- feedback_en: one or two concrete sentences: what was right, what to fix.
- corrected_answer: a model answer at the student's level.
- If the answer is empty or unrelated, mark incorrect and explain briefly.
- Do not penalise a correct answer for using a simpler synonym than the reference.
"""

USER = """Grade this answer.

Level: {level}
Question/task: {question}
Reference answer or rubric: {rubric}
Points available: {points}

<student_text>
{answer}
</student_text>

Return only the structured evaluation.
"""
