"""Reading comprehension: German passages, glossaries and graded questions."""

from __future__ import annotations

import streamlit as st

from backend.services import reading_service
from backend.ui import components
from backend.utils.errors import GermanAIError


def _exercise_key(level: str, theme: str) -> str:
    return f"ga_reading_exercise_{level}_{theme.replace(' ', '_')}"


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Reading",
        "Read natural German at your level, check unfamiliar words in the glossary and answer comprehension questions.",
        eyebrow="Skills",
    )
    level = components.active_level(context)
    themes = reading_service.themes(level)
    if not themes:
        components.empty_state(
            "No reading themes",
            "Check curriculum/themes.json for the reading theme list.",
            icon="ðŸ“–",
        )
        return

    columns = st.columns([2, 1])
    with columns[0]:
        theme = st.selectbox("Theme", themes, key=f"reading_theme_{level}")
    with columns[1]:
        count = st.slider("Questions", 3, 6, 4, key=f"reading_count_{level}")

    if st.button("Generate a reading passage", key="reading_generate", type="primary"):
        if not components.require_ai():
            return
        try:
            with st.spinner("Writing a new passageâ€¦"):
                st.session_state[_exercise_key(level, theme)] = reading_service.generate(
                    context, level=level, theme=theme, count=count
                )
        except GermanAIError as exc:
            st.error(exc.user_message)

    key = _exercise_key(level, theme)
    exercise = st.session_state.get(key)
    if not exercise:
        components.empty_state(
            "Ready when you are",
            "Choose a theme and generate an exercise. Every passage includes a level-matched glossary.",
            icon="ðŸ“–",
        )
    else:
        st.markdown(f"### {exercise.get('title', 'Reading passage')}")
        st.caption(f"{theme} - {level}")
        st.markdown(
            f"<div class='info-card'><p style='font-size:1.05rem; line-height:1.75;'>"
            f"{exercise.get('passage', '').replace(chr(10), '<br>')}</p></div>",
            unsafe_allow_html=True,
        )

        glossary = exercise.get("glossary") or []
        if glossary:
            with st.expander("Glossary / Wortschatz"):
                for entry in glossary:
                    st.markdown(f"**{entry.get('german', '')}** - {entry.get('english', '')}")
                    if components.show_urdu(context) and entry.get("urdu"):
                        components.urdu_block(str(entry["urdu"]))

        questions = exercise.get("questions") or []
        answers: dict[int, str] = {}
        with st.form(f"reading_form_{level}_{theme}"):
            for index, question in enumerate(questions):
                answers[index] = components.question_input(
                    question, key=f"reading_q_{level}_{theme}", index=index
                )
            submitted = st.form_submit_button("Submit answers", type="primary")

        result_key = f"ga_reading_result_{level}_{theme}"
        if submitted:
            if not any(str(value).strip() for value in answers.values()):
                st.warning("Answer at least one question before submitting.")
            else:
                try:
                    st.session_state[result_key] = reading_service.grade(
                        context, level=level, exercise=exercise, answers=answers
                    )
                except GermanAIError as exc:
                    st.error(exc.user_message)

        result = st.session_state.get(result_key)
        if result:
            st.divider()
            components.metric_cards(
                [
                    {
                        "label": "Score",
                        "value": f"{result['score']:.0f}%",
                        "hint": f"{result['correct']} of {result['total']} correct",
                        "tone": "ok" if result["score"] >= 70 else "warn",
                    }
                ]
            )
            components.render_results(result.get("graded") or [])

    st.divider()
    st.markdown("### Recent reading")
    try:
        history = reading_service.history(context, limit=8)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not history:
        st.caption("Completed reading exercises will appear here.")
    for attempt in history:
        created = str(attempt.get("created_at", ""))[:16].replace("T", " ")
        with st.expander(
            f"{created} - {attempt.get('passage_title', 'Reading')} - "
            f"{float(attempt.get('score_percent', 0) or 0):.0f}%"
        ):
            st.markdown(str(attempt.get("passage_text", ""))[:2000])
