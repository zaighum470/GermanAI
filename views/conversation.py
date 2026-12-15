"""AI conversation: scenario role-play and saved history."""

from __future__ import annotations

from typing import Any

import streamlit as st

from backend.services import content_library, conversation_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from config import get_settings

ACTIVE_KEY = "ga_active_conversation"
LAST_REPLY_KEY = "ga_last_conversation_reply"


def _scenario_card(context, scenario: dict[str, Any], level: str) -> None:
    with st.container(border=True):
        st.markdown(f"**{scenario.get('title', 'Scenario')}**")
        st.caption(str(scenario.get("description", "")))
        goals = scenario.get("goals") or []
        if goals:
            st.markdown("\n".join(f"- {goal}" for goal in goals))
        if st.button(
            "Start role-play",
            key=f"start_scenario_{scenario.get('slug')}",
            type="primary",
            width="stretch",
        ):
            if not components.require_ai():
                return
            try:
                conversation = conversation_service.start_scenario(context, scenario, level)
            except GermanAIError as exc:
                st.error(exc.user_message)
            else:
                st.session_state[ACTIVE_KEY] = str(conversation["id"])
                st.session_state.pop(LAST_REPLY_KEY, None)
                st.rerun()


def _render_corrections(corrections: list[dict[str, Any]]) -> None:
    for correction in corrections:
        if not isinstance(correction, dict):
            continue
        st.markdown(
            f"<div class='mistake-card'><span class='wrong'>X {correction.get('original', '')}</span>"
            f"<span class='right'>âœ“ {correction.get('corrected', '')}</span>"
            f"<p>{correction.get('explanation_en', '')}</p></div>",
            unsafe_allow_html=True,
        )
        if correction.get("explanation_ur"):
            components.urdu_block(str(correction["explanation_ur"]))


def _chat(context, conversation: dict[str, Any]) -> None:
    conversation_id = str(conversation["id"])
    header_left, header_right = st.columns([4, 1], vertical_alignment="center")
    with header_left:
        st.markdown(f"### {conversation.get('title', 'Conversation')}")
        st.caption(
            f"{str(conversation.get('conversation_type', 'scenario')).title()} - "
            f"{conversation.get('level_code', '')}"
        )
    with header_right:
        if st.button("Back", key="conv_back", width="stretch"):
            st.session_state.pop(ACTIVE_KEY, None)
            st.session_state.pop(LAST_REPLY_KEY, None)
            st.rerun()

    try:
        messages = conversation_service.messages(context, conversation_id)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    for message in messages:
        role = "assistant" if message.get("role") == "assistant" else "user"
        with st.chat_message(role):
            st.markdown(str(message.get("content", "")))
            corrections = message.get("corrections") or []
            if isinstance(corrections, list) and corrections:
                with st.expander("Corrections"):
                    _render_corrections(corrections)

    last_reply = st.session_state.get(LAST_REPLY_KEY)
    if last_reply:
        with st.expander("Translation and notes for the latest reply", expanded=False):
            st.markdown(str(last_reply.get("translation_en", "")))
            if components.show_urdu(context) and last_reply.get("translation_ur"):
                components.urdu_block(str(last_reply["translation_ur"]))
            if last_reply.get("grammar_note_en"):
                st.caption("Grammar note: " + str(last_reply["grammar_note_en"]))

    settings = get_settings()
    prompt = st.chat_input(
        "Write in German â€” mistakes are welcome.",
        key="ga_conversation_input",
        disabled=not settings.ai_configured,
    )
    if prompt:
        try:
            with st.spinner("Your conversation partner is replyingâ€¦"):
                outcome = conversation_service.send_message(context, conversation_id, prompt)
        except GermanAIError as exc:
            st.error(exc.user_message)
        else:
            st.session_state[LAST_REPLY_KEY] = outcome.get("reply") or {}
            st.rerun()

    with st.expander("Conversation options"):
        if st.button("Archive this conversation", key="conv_archive"):
            components.run_action(
                lambda: conversation_service.archive(context, conversation_id),
                success="Conversation archived.",
            )
        st.caption(
            "The assistant keeps a short running summary so long conversations stay coherent."
        )


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "AI Conversation",
        "Practise real German in everyday situations. The tutor replies in German and corrects your mistakes.",
        eyebrow="Skills",
    )
    level = components.active_level(context)

    active_id = st.session_state.get(ACTIVE_KEY)
    if active_id:
        try:
            conversation = conversation_service.get_conversation(context, str(active_id))
        except GermanAIError:
            st.session_state.pop(ACTIVE_KEY, None)
            st.warning("That conversation is no longer available.")
        else:
            _chat(context, conversation)
            return

    settings = get_settings()
    if not settings.ai_configured:
        st.warning(
            "AI conversation needs **GROQ_API_KEY**. You can still browse the scenarios below."
        )

    scenarios = content_library.conversation_scenarios(level)
    st.markdown("### Choose a scenario")
    if scenarios:
        rows = scenarios
        for start in range(0, len(rows), 2):
            columns = st.columns(2)
            for offset, scenario in enumerate(rows[start : start + 2]):
                with columns[offset]:
                    _scenario_card(context, scenario, level)
    else:
        components.empty_state(
            "No scenarios available",
            "The scenario library could not be loaded from curriculum/scenarios.json.",
            icon="ðŸ’¬",
        )

    st.divider()
    st.markdown("### Recent conversations")
    try:
        conversations = conversation_service.list_conversations(context)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not conversations:
        st.caption("Your saved conversations will appear here.")
    for item in conversations[:10]:
        with st.container(border=True):
            columns = st.columns([4, 1])
            with columns[0]:
                st.markdown(f"**{item.get('title', 'Conversation')}**")
                st.caption(
                    f"{str(item.get('status', 'active')).title()} - "
                    f"{item.get('conversation_type', 'scenario')} - {item.get('level_code', '')}"
                )
            with columns[1]:
                if st.button("Resume", key=f"resume_{item['id']}", width="stretch"):
                    st.session_state[ACTIVE_KEY] = str(item["id"])
                    st.session_state.pop(LAST_REPLY_KEY, None)
                    st.rerun()
