"""Personal AI Tutor: open-ended Q&A and guided questions."""

from __future__ import annotations

import streamlit as st

from backend.services import conversation_service, tutor_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from config import get_settings

TUTOR_CONVERSATION_KEY = "ga_tutor_conv_id"


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "AI Personal Tutor",
        "Ask questions about German grammar, vocabulary, pronunciation or cultural context. Quick prompts help get you started.",
        eyebrow="Support",
    )

    level = context.effective_level

    # Ensure tutor conversation exists
    conv_id = st.session_state.get(TUTOR_CONVERSATION_KEY)
    if not conv_id:
        try:
            # Check existing tutor conversation from DB or create a fresh one
            existing = conversation_service.list_conversations(context, conversation_type="tutor")
            active = next((c for c in existing if c.get("status") == "active"), None)
            if active:
                conv_id = str(active["id"])
            else:
                conv = tutor_service.start(context)
                conv_id = str(conv["id"])
            st.session_state[TUTOR_CONVERSATION_KEY] = conv_id
        except GermanAIError as exc:
            st.error(exc.user_message)
            return

    st.markdown("### Quick questions for your level")
    prompts = tutor_service.quick_prompts(level)
    cols = st.columns(len(prompts))
    clicked_prompt: str | None = None
    for idx, (col, q_text) in enumerate(zip(cols, prompts, strict=False)):
        with col:
            if st.button(q_text, key=f"tutor_quick_{idx}", width="stretch"):
                clicked_prompt = q_text

    st.divider()

    try:
        messages = conversation_service.messages(context, conv_id)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    for msg in messages:
        role = "assistant" if msg.get("role") == "assistant" else "user"
        with st.chat_message(role):
            st.markdown(str(msg.get("content", "")))
            corrections = msg.get("corrections") or []
            if isinstance(corrections, list) and corrections:
                with st.expander("Corrections and feedback"):
                    for c in corrections:
                        if isinstance(c, dict):
                            st.markdown(
                                f"<div class='mistake-card'><span class='wrong'>✗ {c.get('original', '')}</span>"
                                f"<span class='right'>✓ {c.get('corrected', '')}</span>"
                                f"<p>{c.get('explanation_en', '')}</p></div>",
                                unsafe_allow_html=True,
                            )
                            if c.get("explanation_ur"):
                                components.urdu_block(str(c["explanation_ur"]))

    settings = get_settings()
    user_input = st.chat_input(
        "Ask a grammar rule, translation, or sentence check...",
        key="ga_tutor_chat_input",
        disabled=not settings.ai_configured,
    )

    to_send = clicked_prompt or user_input
    if to_send:
        if not components.require_ai():
            return
        try:
            with st.spinner("Your tutor is thinking…"):
                tutor_service.ask(context, conv_id, to_send)
        except GermanAIError as exc:
            st.error(exc.user_message)
        else:
            st.rerun()

    st.divider()
    col1, col2 = st.columns([4, 1])
    with col1:
        st.caption("Your tutor remembers the ongoing context of this conversation.")
    with col2:
        if st.button("New session", key="tutor_reset_btn", width="stretch"):
            conversation_service.archive(context, conv_id)
            st.session_state.pop(TUTOR_CONVERSATION_KEY, None)
            components.flash("Started a fresh tutor session.")
            st.rerun()
