"""Personal AI tutor helpers (shares the conversation pipeline)."""

from __future__ import annotations

from typing import Any

from backend.auth.guard import StudentContext
from backend.services import conversation_service

QUICK_PROMPTS = {
    "A1": [
        "Explain when to use 'der', 'die' and 'das'.",
        "How do I conjugate regular verbs in the present tense?",
        "What is the difference between 'ich bin' and 'ich habe'?",
        "Correct my sentence: Ich gehe nach Hause mit dem Bus.",
    ],
    "A2": [
        "Explain when to use Perfekt with 'sein' instead of 'haben'.",
        "How do I choose between 'weil', 'dass' and 'wenn'?",
        "Explain the dative case with a simple example.",
        "Correct my sentence: Ich habe nach Berlin gefahren mit dem Zug.",
    ],
}


def start(context: StudentContext) -> dict[str, Any]:
    return conversation_service.start_tutor(context, context.effective_level)


def quick_prompts(level: str) -> list[str]:
    return QUICK_PROMPTS.get(level, QUICK_PROMPTS["A1"])


def ask(context: StudentContext, conversation_id: str, question: str) -> dict[str, Any]:
    return conversation_service.send_message(context, conversation_id, question)
