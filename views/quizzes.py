"""Quizzes, placement tests, mock exams and test history."""

from __future__ import annotations

import streamlit as st

from backend.services import quiz_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from backend.utils.scoring import grade_label

QUIZ_TYPE_LABELS = {
    "grammar": "Grammar practice",
    "vocabulary": "Vocabulary check",
    "sentence_formation": "Sentence formation",
    "translation": "Translation",
    "fill_blank": "Fill in the blank",
    "multiple_choice": "Multiple choice",
    "placement": "Placement test (determines starting level)",
    "mock_exam": "Full mock exam",
}

CATEGORY_OPTIONS = {
    "A1": [
        "Verbs and present tense",
        "Nouns, gender and articles",
        "Nominative and accusative",
        "Daily routine and time",
        "Food, shopping and cafes",
        "Family and home",
        "Modal verbs",
        "General mixed",
    ],
    "A2": [
        "Dative case",
        "Two-way prepositions",
        "Perfekt (haben vs sein)",
        "Reflexive verbs",
        "Subordinate clauses (weil, dass, wenn)",
        "Adjective endings",
        "Comparative and superlative",
        "General mixed",
    ],
}

ACTIVE_ATTEMPT_KEY = "ga_active_quiz"
LAST_GRADED_KEY = "ga_last_quiz_result"


def _render_active_quiz(context) -> None:
    bundle = st.session_state.get(ACTIVE_ATTEMPT_KEY)
    if not bundle:
        return
    attempt = bundle["attempt"]
    questions = bundle["questions"]
    attempt_id = str(attempt["id"])

    header_left, header_right = st.columns([4, 1], vertical_alignment="center")
    with header_left:
        st.markdown(
            f"### {QUIZ_TYPE_LABELS.get(str(attempt.get('quiz_type')), 'Quiz')} - {attempt.get('level_code')}"
        )
        st.caption(
            f"Category: {attempt.get('category', 'mixed')} - {len(questions)} questions"
        )
    with header_right:
        if st.button("Abandon quiz", key="quiz_abandon", width="stretch"):
            from backend.database.repositories import quizzes_repo

            quizzes_repo.abandon_attempt(context.client, context.user_id, attempt_id)
            st.session_state.pop(ACTIVE_ATTEMPT_KEY, None)
            components.flash("Quiz abandoned.", "warning")
            st.rerun()

    answers: dict[str, str] = {}
    with st.form(f"quiz_form_{attempt_id}"):
        for index, question in enumerate(questions):
            qid = str(question["id"])
            answers[qid] = components.question_input(
                question, key=f"quiz_ans_{attempt_id}", index=index
            )
        submitted = st.form_submit_button("Submit answers for grading", type="primary")

    if submitted:
        if not any(str(ans).strip() for ans in answers.values()):
            st.warning("Please answer at least one question before submitting.")
        else:
            try:
                with st.spinner("Grading your quizâ€¦"):
                    result = quiz_service.grade(
                        context, attempt=attempt, questions=questions, answers=answers
                    )
            except GermanAIError as exc:
                st.error(exc.user_message)
            else:
                st.session_state.pop(ACTIVE_ATTEMPT_KEY, None)
                st.session_state[LAST_GRADED_KEY] = result
                st.rerun()


def _render_graded_result(result: dict) -> None:
    score = result["score"]
    percent = score.score_percent
    components.metric_cards(
        [
            {
                "label": "Final score",
                "value": f"{percent:.0f}%",
                "hint": f"{grade_label(percent)}",
                "tone": "ok" if percent >= 70 else ("warn" if percent >= 50 else ""),
            },
            {
                "label": "Correct answers",
                "value": f"{score.correct_answers} / {score.total_questions}",
                "hint": f"{score.points_earned:.1f} of {score.points_possible:.1f} points",
            },
        ]
    )

    if result.get("suggested_level"):
        st.info(
            f"Based on this placement test, your recommended starting level is "
            f"**{result['suggested_level']}**. You can update this in Profile and Settings."
        )

    st.markdown("#### Review your answers")
    for index, item in enumerate(result.get("graded") or [], start=1):
        question = item["question"]
        is_correct = item["is_correct"]
        icon = "âœ…" if is_correct else "âŒ"
        points_text = f"{item['points_earned']:.1f} / {item['points']} pts"
        with st.container(border=True):
            st.markdown(f"**{index}. {icon} {question.get('prompt', '')}**")
            st.caption(f"Your answer: **{item['answer'] or '-'}** - {points_text}")
            if not is_correct:
                st.markdown(f"Correct answer: **{question.get('correct_answer', '')}**")
            explanation = question.get("explanation") or item.get("feedback")
            if explanation:
                st.caption(f"Explanation: {explanation}")

    if st.button("Start another quiz", key="quiz_reset", type="primary"):
        st.session_state.pop(LAST_GRADED_KEY, None)
        st.rerun()


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Quizzes and Tests",
        "Deterministic grading with optional AI evaluations for open answers. Placement tests and mock exams included.",
        eyebrow="Assess",
    )

    if st.session_state.get(ACTIVE_ATTEMPT_KEY):
        _render_active_quiz(context)
        return

    last_result = st.session_state.get(LAST_GRADED_KEY)
    if last_result:
        st.markdown("### Latest quiz results")
        _render_graded_result(last_result)
        st.divider()

    level = components.active_level(context)
    st.markdown("### Create a new quiz")

    col1, col2, col3 = st.columns(3)
    with col1:
        quiz_type = st.selectbox(
            "Quiz type",
            list(QUIZ_TYPE_LABELS),
            key=f"quiz_type_{level}",
            format_func=lambda k: QUIZ_TYPE_LABELS[k],
        )
    with col2:
        category_list = CATEGORY_OPTIONS.get(level, CATEGORY_OPTIONS["A1"])
        category = st.selectbox("Category", category_list, key=f"quiz_category_{level}")
    with col3:
        count = st.slider("Number of questions", 3, 10, 5, key=f"quiz_count_{level}")

    if st.button("Generate quiz", key="quiz_create_btn", type="primary"):
        if not components.require_ai():
            return
        try:
            with st.spinner("Designing your quiz questionsâ€¦"):
                bundle = quiz_service.generate(
                    context,
                    level=level,
                    quiz_type=quiz_type,
                    category=category,
                    count=count,
                )
        except GermanAIError as exc:
            st.error(exc.user_message)
        else:
            st.session_state[ACTIVE_ATTEMPT_KEY] = bundle
            st.session_state.pop(LAST_GRADED_KEY, None)
            st.rerun()

    st.divider()
    st.markdown("### Past quiz attempts")
    try:
        history = quiz_service.history(context, limit=10)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    if not history:
        st.caption("No completed quizzes yet. Generate your first one above!")
        return

    for attempt in history:
        created = str(attempt.get("created_at", ""))[:16].replace("T", " ")
        status = attempt.get("status", "unknown")
        score = attempt.get("score_percent")
        score_display = f"{float(score):.0f}%" if score is not None else "In progress"
        type_label = QUIZ_TYPE_LABELS.get(str(attempt.get("quiz_type")), str(attempt.get("quiz_type")))
        with st.expander(
            f"{created} - {type_label} ({attempt.get('level_code')}) - Score: {score_display} [{status}]"
        ):
            st.caption(f"Category: {attempt.get('category')} - Total questions: {attempt.get('total_questions')}")
            if attempt.get("correct_answers") is not None:
                st.caption(f"Correct answers: {attempt.get('correct_answers')}")
