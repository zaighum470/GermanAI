"""Listening practice: AI-generated audio scripts, questions and grading."""

from __future__ import annotations

import streamlit as st

from backend.services import listening_service
from backend.ui import components
from backend.utils.errors import GermanAIError


def _exercise_key(level: str, theme: str) -> str:
    return f"ga_listening_exercise_{level}_{theme.replace(' ', '_')}"


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Listening",
        "Hear natural German, answer comprehension questions and read the transcript afterwards.",
        eyebrow="Skills",
    )
    level = components.active_level(context)
    themes = listening_service.themes(level)
    if not themes:
        components.empty_state(
            "No listening themes",
            "Check curriculum/themes.json for the listening theme list.",
            icon="ðŸŽ§",
        )
        return

    columns = st.columns([2, 1])
    with columns[0]:
        theme = st.selectbox("Theme", themes, key=f"listening_theme_{level}")
    with columns[1]:
        count = st.slider("Questions", 3, 6, 4, key=f"listening_count_{level}")

    if st.button("Generate a listening exercise", key="listening_generate", type="primary"):
        if not components.require_ai():
            return
        try:
            with st.spinner("Writing and preparing your exerciseâ€¦"):
                st.session_state[_exercise_key(level, theme)] = listening_service.generate(
                    context, level=level, theme=theme, count=count
                )
        except GermanAIError as exc:
            st.error(exc.user_message)

    key = _exercise_key(level, theme)
    exercise = st.session_state.get(key)
    if not exercise:
        components.empty_state(
            "Ready when you are",
            "Choose a theme and generate an exercise. The audio uses natural German text-to-speech.",
            icon="ðŸŽ§",
        )
    else:
        st.markdown(f"### {exercise.get('title', 'Listening exercise')}")
        st.caption(f"{theme} - {level} - listen as many times as you like")
        script = str(exercise.get("tts_script") or exercise.get("transcript") or "")
        components.speak_button(script, key=f"listening_audio_{level}_{theme}", label="Play audio")
        with st.expander("Show transcript (try the questions first!)"):
            st.markdown(script)

        questions = exercise.get("questions") or []
        answers: dict[int, str] = {}
        with st.form(f"listening_form_{level}_{theme}"):
            for index, question in enumerate(questions):
                answers[index] = components.question_input(
                    question, key=f"listening_q_{level}_{theme}", index=index
                )
            submitted = st.form_submit_button("Submit answers", type="primary")

        result_key = f"ga_listening_result_{level}_{theme}"
        if submitted:
            if not any(str(value).strip() for value in answers.values()):
                st.warning("Answer at least one question before submitting.")
            else:
                try:
                    st.session_state[result_key] = listening_service.grade(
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
            st.markdown("#### Full transcript")
            st.markdown(script)

    st.divider()
    st.markdown("### Recent listening")
    try:
        history = listening_service.history(context, limit=8)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not history:
        st.caption("Completed listening exercises will appear here.")
    for attempt in history:
        created = str(attempt.get("created_at", ""))[:16].replace("T", " ")
        with st.expander(
            f"{created} - {attempt.get('exercise_title', 'Listening')} - "
            f"{float(attempt.get('score_percent', 0) or 0):.0f}%"
        ):
            st.markdown(str(attempt.get("transcript", ""))[:2000])
