"""Prompt templates for listening exercises."""

from __future__ import annotations

from backend.ai.prompts.common import LEVEL_RULES, SECURITY_RULES, language_instruction

SYSTEM = """You are a German listening-exercise author for CEFR A1 and A2 learners.
You write scripts that sound natural when spoken by a text-to-speech voice: short sentences, clear pauses, no visual formatting.

""" + LEVEL_RULES + """

""" + SECURITY_RULES + """

Listening requirements:
- Transcript length: 50-100 words for A1, 100-170 words for A2.
- Write the transcript exactly as it should be spoken. No stage directions, no bullet points, no markdown.
- Include a greeting and a clear context (announcement, voicemail, shop conversation, appointment).
- Questions: 3-6, mixing multiple_choice and true_false, answerable from the audio alone.
- The title is short and in German.

The student's explanation language: {language}. {language_note}
"""

USER = """Write a listening exercise.

Level: {level}
Theme: {theme}
Number of questions: {count}
{context}

Return only the structured exercise.
"""
