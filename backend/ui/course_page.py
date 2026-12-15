"""Shared A1/A2 course browser used by the two course pages."""

from __future__ import annotations

from typing import Any

import streamlit as st

from backend.auth.guard import StudentContext
from backend.services import curriculum_service
from backend.ui import components, lesson_view
from backend.utils.errors import GermanAIError

SELECTED_LESSON_KEY = "ga_selected_lesson"
SELECTED_LEVEL_KEY = "ga_selected_lesson_level"


def open_lesson(lesson: dict[str, Any], level: str) -> None:
    st.session_state[SELECTED_LESSON_KEY] = str(lesson.get("id"))
    st.session_state[SELECTED_LEVEL_KEY] = level


def clear_lesson() -> None:
    st.session_state.pop(SELECTED_LESSON_KEY, None)
    st.session_state.pop(SELECTED_LEVEL_KEY, None)


def render_course(context: StudentContext, level: str) -> None:
    components.page_header(
        f"{level} German",
        f"The complete {level} curriculum: seven modules, authored explanations, examples and practice.",
        eyebrow="Course",
    )

    try:
        tree = curriculum_service.level_tree(context.client, context.user_id, level)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    components.metric_cards(
        [
            {
                "label": "Lessons completed",
                "value": f"{tree['completed_lessons']} / {tree['total_lessons']}",
                "hint": f"{tree['completion_percent']}% of the course",
                "tone": "ok" if tree["completion_percent"] >= 50 else "",
            },
            {
                "label": "Modules",
                "value": str(len(tree["modules"])),
                "hint": "Each module has four focused lessons",
            },
            {
                "label": "Your level",
                "value": level,
                "hint": "Switch levels from the sidebar",
            },
        ]
    )
    components.progress_bar(tree["completion_percent"], label=f"{level} course progress")

    selected_id = st.session_state.get(SELECTED_LESSON_KEY)
    selected_level = st.session_state.get(SELECTED_LEVEL_KEY)
    if selected_id and selected_level == level:
        try:
            module, lesson, progress_row = curriculum_service.lesson_detail(
                context.client, context.user_id, str(selected_id)
            )
        except GermanAIError as exc:
            st.error(exc.user_message)
            clear_lesson()
            return
        if st.button("← Back to all lessons", key=f"back_{level}"):
            clear_lesson()
            st.rerun()
        lesson_view.render_lesson(context, module, lesson, progress_row)
        return

    next_pair = curriculum_service.next_lesson(context.client, context.user_id, level)
    if next_pair:
        module, lesson = next_pair
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown(f"**Continue with: {lesson.get('title', '')}**")
                st.caption(
                    f"Module {module.get('module_number')} · {module.get('title')} · "
                    f"{int(lesson.get('estimated_minutes', 10) or 10)} minutes"
                )
            with right:
                if st.button("Open lesson", key=f"continue_{level}", type="primary"):
                    open_lesson(lesson, level)
                    st.rerun()

    for module in tree["modules"]:
        total = int(module.get("lesson_count", 0) or 0)
        done = int(module.get("completed_lessons", 0) or 0)
        expanded = done < total
        with st.expander(
            f"Module {module.get('module_number')} · {module.get('title')}  —  {done}/{total} complete",
            expanded=expanded,
        ):
            if module.get("description"):
                st.caption(str(module["description"]))
            components.progress_bar(int(module.get("completion_percent", 0) or 0))
            for lesson in module.get("lessons", []):
                completed = bool(lesson.get("completed"))
                status = "✅" if completed else ("▶️" if lesson.get("progress") else "○")
                columns = st.columns([0.4, 5, 1.2, 1.1])
                with columns[0]:
                    st.markdown(status)
                with columns[1]:
                    st.markdown(f"**{lesson.get('title', '')}**")
                    st.caption(
                        f"{str(lesson.get('lesson_type', '')).replace('_', ' ').title()} · "
                        f"{int(lesson.get('estimated_minutes', 10) or 10)} min"
                    )
                with columns[2]:
                    st.caption(str(lesson.get("summary", ""))[:90])
                with columns[3]:
                    label = "Review" if completed else "Open"
                    if st.button(label, key=f"open_{level}_{lesson.get('id')}"):
                        open_lesson(lesson, level)
                        st.rerun()

    st.divider()
    st.caption(
        "Lessons are authored for GermanAI. Use the Grammar Academy for extra explanations, "
        "or the AI Tutor when something is unclear."
    )
