"""Learning path: the A1/A2 roadmap and a resume point."""

from __future__ import annotations

import streamlit as st

from backend.services import curriculum_service
from backend.ui import components, navigation
from backend.utils.errors import GermanAIError

LEVEL_BLURB = {
    "A1": "Everyday expressions, introductions, shopping, travel and simple requests.",
    "A2": "Familiar topics, past events, plans, opinions and longer everyday exchanges.",
}


def _level_block(context, level: str) -> None:
    try:
        tree = curriculum_service.level_tree(context.client, context.user_id, level)
        next_pair = curriculum_service.next_lesson(context.client, context.user_id, level)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    with st.container(border=True):
        head, action = st.columns([4, 1], vertical_alignment="center")
        with head:
            st.markdown(f"### {level} German")
            st.caption(LEVEL_BLURB[level])
        with action:
            if st.button(
                f"Open {level} course",
                key=f"path_open_{level}",
                type="primary" if context.effective_level == level else "secondary",
                width="stretch",
            ):
                navigation.switch_to("a1_course" if level == "A1" else "a2_course")

        components.progress_bar(
            tree["completion_percent"],
            label=f"{tree['completed_lessons']} of {tree['total_lessons']} lessons complete",
        )
        if next_pair:
            module, lesson = next_pair
            st.caption(
                f"Next up: **{lesson.get('title', '')}** · Module {module.get('module_number')} "
                f"— {module.get('title', '')}"
            )
        for module in tree["modules"][:3]:
            done = int(module.get("completed_lessons", 0) or 0)
            total = int(module.get("lesson_count", 0) or 0)
            st.markdown(
                f"<div class='status-card {'ok' if done == total and total else ''}'>"
                f"<span class='dot'></span><div><strong>Module {module.get('module_number')} · "
                f"{module.get('title', '')}</strong><span>{done}/{total} lessons · "
                f"{int(module.get('estimated_minutes', 0) or 0)} minutes</span></div></div>",
                unsafe_allow_html=True,
            )
        if len(tree["modules"]) > 3:
            st.caption(f"+ {len(tree['modules']) - 3} more modules inside the course.")


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "My Learning Path",
        "A structured journey from your first German sentence to confident A2 conversations.",
        eyebrow="Roadmap",
    )

    st.markdown(
        """
        <div class="info-card">
          <strong>How the path works</strong>
          <p>Each level has seven modules and four lessons per module. Lessons combine an explanation,
          examples, common mistakes and practice. Vocabulary becomes a spaced-repetition deck, and
          the AI tools add feedback on top of the authored curriculum.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for level in ("A1", "A2"):
        _level_block(context, level)

    st.divider()
    st.markdown("### Suggested weekly rhythm")
    columns = st.columns(3)
    for column, (title, body) in zip(
        columns,
        [
            ("Days 1-2", "Two authored lessons, then add new words from the lesson to your deck."),
            ("Days 3-4", "Review due vocabulary, one listening or reading exercise, and a quiz."),
            ("Days 5-7", "Speaking or writing feedback, a conversation role-play, then your AI study plan."),
        ],
        strict=False,
    ):
        with column:
            st.markdown(
                f"<div class='feature-card'><strong>{title}</strong><p>{body}</p></div>",
                unsafe_allow_html=True,
            )
