"""Render one authored lesson following the content contract in ARCHITECTURE §7.4."""

from __future__ import annotations

from typing import Any

import streamlit as st

from backend.auth.guard import StudentContext
from backend.services import curriculum_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from backend.utils.scoring import grade_answer

TYPE_LABELS = {
    "grammar": "Grammar",
    "vocabulary": "Vocabulary",
    "communication": "Communication",
    "practice": "Practice",
    "assessment": "Assessment",
}


def _progress_state(progress_row: dict[str, Any] | None) -> str:
    if not progress_row:
        return "Not started"
    return "Completed" if progress_row.get("status") == "completed" else "In progress"


def render_lesson(
    context: StudentContext,
    module: dict[str, Any],
    lesson: dict[str, Any],
    progress_row: dict[str, Any] | None = None,
) -> None:
    content = lesson.get("content") or {}
    lesson_id = str(lesson.get("id", lesson.get("slug", "lesson")))
    completed = bool(progress_row and progress_row.get("status") == "completed")
    state = _progress_state(progress_row)

    st.caption(
        f"Module {module.get('module_number', '')} · {module.get('title', '')}"
        f" · Lesson {lesson.get('sort_order', '')}"
    )
    st.markdown(f"## {lesson.get('title', 'Lesson')}")
    st.markdown(
        components.chip(TYPE_LABELS.get(str(lesson.get("lesson_type")), "Lesson"))
        + components.chip(f"{int(lesson.get('estimated_minutes', 10) or 10)} min")
        + components.chip(state, "ok" if completed else ""),
        unsafe_allow_html=True,
    )

    if completed:
        st.success("You have completed this lesson. Revisit it any time — the practice still counts.")
    elif progress_row:
        st.info("You started this lesson. Work through the exercises, then mark it complete.")
    else:
        if st.button("Start this lesson", key=f"start_{lesson_id}", type="primary"):
            try:
                curriculum_service.start_lesson(context, lesson_id=lesson_id)
                components.flash("Lesson started. Take your time and enjoy it!")
                st.rerun()
            except GermanAIError as exc:
                st.error(exc.user_message)

    objectives = content.get("objectives") or []
    if objectives:
        st.markdown("#### What you will learn")
        st.markdown("\n".join(f"- {item}" for item in objectives))

    explanation = content.get("explanation") or {}
    if explanation:
        st.markdown("#### Explanation")
        components.bilingual(
            str(explanation.get("en", "")), str(explanation.get("ur", "")), context
        )

    structure = str(content.get("structure") or "").strip()
    if structure:
        st.markdown("#### Pattern")
        st.code(structure, language="text")

    rules = content.get("rules") or []
    if rules:
        st.markdown("#### Rules")
        for index, rule in enumerate(rules, start=1):
            st.markdown(f"**{index}. {rule.get('title', '')}**")
            components.bilingual(
                str(rule.get("detail_en", "")), str(rule.get("detail_ur", "")), context
            )

    examples = content.get("examples") or []
    if examples:
        st.markdown("#### Examples")
        for index, example in enumerate(examples):
            with st.container(border=True):
                left, right = st.columns([5, 1])
                with left:
                    st.markdown(f"**{example.get('de', '')}**")
                    st.caption(str(example.get("en", "")))
                    if components.show_urdu(context) and example.get("ur"):
                        components.urdu_block(str(example["ur"]))
                with right:
                    components.speak_button(
                        str(example.get("de", "")),
                        key=f"lesson-{lesson_id}-example-{index}",
                        label="Play",
                    )

    mistakes = content.get("common_mistakes") or []
    if mistakes:
        st.markdown("#### Common mistakes")
        for mistake in mistakes:
            st.markdown(
                f"<div class='mistake-card'>"
                f"<span class='wrong'>✗ {mistake.get('wrong', '')}</span>"
                f"<span class='right'>✓ {mistake.get('right', '')}</span>"
                f"<p>{mistake.get('why_en', '')}</p>"
                + (
                    f"<div class='urdu-text' dir='rtl'>{mistake.get('why_ur', '')}</div>"
                    if components.show_urdu(context) and mistake.get("why_ur")
                    else ""
                )
                + "</div>",
                unsafe_allow_html=True,
            )

    exercises = content.get("exercises") or []
    if exercises:
        st.markdown("#### Practice")
        st.caption("Check each answer yourself. The result helps score the lesson but never blocks you.")
        result_key = f"ga_exercise_results_{lesson_id}"
        results: dict[str, bool] = st.session_state.setdefault(result_key, {})
        for index, exercise in enumerate(exercises):
            qtype = str(exercise.get("type") or "short_answer")
            with st.container(border=True):
                st.markdown(
                    components.chip(qtype.replace("_", " ").title())
                    + f"&nbsp; **{exercise.get('prompt', '')}**",
                    unsafe_allow_html=True,
                )
                given = st.text_input(
                    "Your answer", key=f"ga_exercise_{lesson_id}_{index}", label_visibility="collapsed"
                )
                if st.button("Check answer", key=f"ga_check_{lesson_id}_{index}"):
                    is_correct, _fraction = grade_answer(
                        qtype, str(exercise.get("answer", "")), given
                    )
                    results[str(index)] = is_correct
                    if is_correct:
                        st.success("Correct. Well done!")
                    else:
                        st.error("Not quite yet. Compare with the model answer below.")
                if str(index) in results:
                    st.caption("Last check: " + ("correct ✅" if results[str(index)] else "try again ❌"))
                with st.expander("Show model answer"):
                    st.markdown(f"**{exercise.get('answer', '')}**")
                    explanation = str(exercise.get("explanation") or "")
                    if explanation:
                        st.caption(explanation)

    summary_en = str(content.get("summary_en") or "").strip()
    summary_ur = str(content.get("summary_ur") or "").strip()
    if summary_en or summary_ur:
        st.markdown("#### Summary")
        components.bilingual(summary_en, summary_ur, context)

    st.divider()
    if completed:
        st.caption("Completed lessons can be revisited at any time.")
    else:
        checked = st.session_state.get(f"ga_exercise_results_{lesson_id}", {})
        score = (
            int(round((sum(1 for value in checked.values() if value) / len(checked)) * 100))
            if checked
            else None
        )
        label = "Mark lesson complete"
        if score is not None:
            label += f" · practice score {score}%"
        if st.button(label, key=f"complete_{lesson_id}", type="primary"):
            try:
                outcome = curriculum_service.complete_lesson(
                    context, lesson_id=lesson_id, score=score
                )
                streak = outcome.get("streak") or {}
                current = int(streak.get("current_streak", 0) or 0)
                components.flash(
                    f"Lesson complete! +35 XP. Your current streak is {current} "
                    f"day{'s' if current != 1 else ''}."
                )
                st.rerun()
            except GermanAIError as exc:
                st.error(exc.user_message)
