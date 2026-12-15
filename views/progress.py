"""Progress analytics, learning timeline and AI study plan recommendation."""

from __future__ import annotations

import streamlit as st

from backend.services import progress_service
from backend.ui import components, navigation
from backend.utils.errors import GermanAIError

RECOMMENDATION_KEY = "ga_study_recommendation"


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "My Progress",
        "Analytics across all learning activities, skill breakdowns, achievements and personalized AI study recommendations.",
        eyebrow="Support",
    )

    try:
        data = progress_service.overview(context)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    streak = data.get("streak") or {}
    current_streak = int(streak.get("current_streak", 0) or 0)
    vocab = data.get("vocab") or {}

    components.metric_cards(
        [
            {
                "label": "Overall completion",
                "value": f"{data['overall_percent']}%",
                "hint": f"{data['completed_lessons']} / {data['total_lessons']} lessons",
                "tone": "ok" if data["overall_percent"] >= 50 else "",
            },
            {
                "label": "Current streak",
                "value": f"{current_streak} days",
                "hint": f"Longest: {int(streak.get('longest_streak', 0) or 0)} days",
                "tone": "ok" if current_streak >= 3 else "",
            },
            {
                "label": "Vocabulary learned",
                "value": str(int(vocab.get("learned", 0) or 0)),
                "hint": f"{int(vocab.get('total', 0) or 0)} words saved",
            },
            {
                "label": "Quiz average",
                "value": f"{data['quiz_average']:.0f}%",
                "hint": f"{data['quiz_count']} quizzes taken",
                "tone": "ok" if data["quiz_average"] >= 75 else "",
            },
        ]
    )

    st.markdown("### CEFR Level breakdown")
    levels = data.get("levels") or {}
    col1, col2 = st.columns(2)
    with col1:
        a1_data = levels.get("A1", {})
        st.markdown("**A1 — Beginner**")
        components.progress_bar(
            a1_data.get("percent", 0),
            label=f"{a1_data.get('completed', 0)} of {a1_data.get('total', 0)} lessons",
        )
    with col2:
        a2_data = levels.get("A2", {})
        st.markdown("**A2 — Elementary**")
        components.progress_bar(
            a2_data.get("percent", 0),
            label=f"{a2_data.get('completed', 0)} of {a2_data.get('total', 0)} lessons",
        )

    st.divider()

    st.markdown("### AI Study Plan Recommendation")
    st.caption("Let the AI analyze your strengths, weaknesses, streak and due items to formulate your next focus.")

    if st.button("Generate study plan", key="btn_gen_rec", type="primary"):
        if not components.require_ai():
            return
        try:
            with st.spinner("Analyzing your progress data…"):
                plan = progress_service.recommend(context, data)
                st.session_state[RECOMMENDATION_KEY] = plan
        except GermanAIError as exc:
            st.error(exc.user_message)

    saved_plan = st.session_state.get(RECOMMENDATION_KEY)
    if saved_plan:
        with st.container(border=True):
            st.markdown(f"#### {saved_plan.get('headline', 'Your Study Plan')}")
            encouragement = saved_plan.get("encouragement", "")
            if encouragement:
                st.info(encouragement)
            actions = saved_plan.get("actions") or []
            for idx, action in enumerate(actions, start=1):
                st.markdown(f"**{idx}. {action.get('title', '')}** ({action.get('minutes', 15)} mins)")
                st.caption(f"Why: {action.get('why', '')}")
                st.markdown(action.get("action", ""))
                suggested_page = str(action.get("page", "dashboard"))
                if suggested_page in navigation.page_choices():
                    if st.button(
                        f"Go to {suggested_page.replace('_', ' ').title()}",
                        key=f"rec_jump_{idx}_{suggested_page}",
                    ):
                        navigation.switch_to(suggested_page)
                st.markdown("---")

    st.divider()

    left_col, right_col = st.columns([3, 2])
    with left_col:
        st.markdown("### Recent results timeline")
        results = data.get("recent_results") or []
        if not results:
            st.caption("Complete quizzes, writing tasks, or reading exercises to see your timeline.")
        else:
            for res in results:
                score = res.get("score")
                score_str = f"{float(score):.0f}%" if score is not None else "—"
                time_str = str(res.get("created_at", ""))[:16].replace("T", " ")
                st.markdown(
                    f"<div class='status-card'><span class='dot'></span><div>"
                    f"<strong>{res.get('label', 'Activity')}</strong>"
                    f"<span>Score: {score_str} · {time_str}</span></div></div>",
                    unsafe_allow_html=True,
                )

    with right_col:
        st.markdown("### Areas for revision")
        weak = data.get("weak_categories") or []
        if not weak:
            st.caption("No weak areas identified yet. Keep testing yourself with quizzes.")
        else:
            for item in weak:
                st.markdown(
                    f"**{item.get('topic', 'Category')}** — Average: {item.get('average', 0):.0f}% "
                    f"({item.get('attempts', 0)} attempts)"
                )

        st.markdown("### Unlocked Achievements")
        achievements = data.get("achievements") or []
        if achievements:
            components.chip_row([str(a.get("title", "")) for a in achievements], tone="ok")
        else:
            st.caption("No badges earned yet.")
