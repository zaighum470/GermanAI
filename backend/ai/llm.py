"""Groq chat-model factory (LCEL)."""

from __future__ import annotations

from langchain_groq import ChatGroq

from config import Settings


def build_chat_model(
    settings: Settings,
    *,
    fast: bool = False,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> ChatGroq:
    """Create a configured Groq chat model.

    The API key is validated here, so a missing key produces a friendly
    configuration error before any network call.
    """
    model = settings.groq_model_fast if fast else settings.groq_model
    return ChatGroq(
        api_key=settings.require_groq(),
        model=model,
        temperature=settings.llm_temperature if temperature is None else temperature,
        max_tokens=min(settings.llm_max_tokens, max_tokens or settings.llm_max_tokens),
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
