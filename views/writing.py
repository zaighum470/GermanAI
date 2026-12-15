"""Writing practice: guided tasks, word counting, and detailed AI feedback."""

from __future__ import annotations

import streamlit as st

from backend.services import writing_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from backend.utils.validation import count_words
from config import get_settings


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Writing",
        "Write short German messages, letters and descriptions. Get detailed feedback, mistakes and an improved version.",
        eyebrow="Skills",
    )
    level = components.active_level(context)
    tasks = writing_service.tasks(level)
    if not tasks:
        components.empty_state(
            "No writing tasks",
            "The writing library could not be loaded from curriculum/writing_tasks.json.",
            icon="âœï¸",
        )
        return

    labels = [str(item.get("title", "Task")) for item in tasks]
    choice = st.selectbox("Choose a writing prompt", labels, key=f"writing_task_{level}")
    task = tasks[labels.index(choice)]

    with st.container(border=True):
        st.markdown(f"**{task.get('title', '')}**")
        st.markdown(task.get("prompt", ""))
        min_words = int(task.get("min_words", 20) or 20)
        st.caption(
            f"Type: {str(task.get('type', 'message')).replace('_', ' ').title()} Â· "
            f"Target length: at least {min_words} words"
        )
        checklist = task.get("checklist") or []
        if checklist:
            st.markdown("**Checklist**")
            st.markdown("\n".join(f"- [ ] {item}" for item in checklist))

    settings = get_settings()
    if not settings.ai_configured:
        st.warning("Writing evaluation needs **GROQ_API_KEY**.")

    text_key = f"ga_writing_text_{level}_{task.get('slug')}"
    submission_key = f"ga_writing_submission_{level}_{task.get('slug')}"

    text = st.text_area(
        "Your German text",
        key=text_key,
        height=180,
        placeholder="Write in German. Try to use full sentences and connectors.",
    )
    components.word_count_hint(text or "", minimum=min_words)

    if st.button("Submit for AI feedback", key="writing_submit", type="primary"):
        if not components.require_ai():
            return
        if count_words(text or "") < min_words:
            st.error(f"Please write at least {min_words} words before submitting.")
        else:
            try:
                with st.spinner("Analyzing your Germanâ€¦"):
                    st.session_state[submission_key] = writing_service.evaluate(
                        context,
                        level=level,
                        task_type=str(task.get("type", "short_message")),
                        task_prompt=str(task.get("prompt", "")),
                        text=text or "",
                        min_words=min_words,
                    )
            except GermanAIError as exc:
                st.error(exc.user_message)

    result = st.session_state.get(submission_key)
    if result:
        st.divider()
        st.markdown("### Feedback")
        components.render_writing_evaluation(
            result.get("evaluation") or {}, context, key_prefix="writing_page"
        )

    st.divider()
    st.markdown("### Recent submissions")
    try:
        history = writing_service.history(context, limit=8)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not history:
        st.caption("Your writing submissions will appear here.")
    for item in history:
        created = str(item.get("created_at", ""))[:16].replace("T", " ")
        with st.expander(
            f"{created} Â· {str(item.get('task_type', 'writing')).replace('_', ' ').title()} Â· "
            f"score {item.get('score', 'â€”')}%"
        ):
            st.markdown(f"**Prompt:** {item.get('prompt', '')}")
            st.markdown(f"**Submitted text:**\n\n{item.get('content', '')}")
            feedback = item.get("ai_feedback") or {}
            corrected = str(feedback.get("corrected_text") or "").strip()
            if corrected:
                st.markdown(f"**Corrected text:**\n\n{corrected}")
