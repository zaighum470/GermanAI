"""Dashboard: today's plan, streaks and a snapshot of learning."""

from __future__ import annotations

import streamlit as st

from backend.services import dashboard_service
from backend.ui import components, navigation
from backend.utils.errors import GermanAIError


def _activity_chart(series: list[dict]) -> None:
    rows = [
        {"Day": str(item["date"])[5:], "Minutes": int(item["minutes_spent"])}
        for item in series
    ]
    st.bar_chart(rows, x="Day", y="Minutes", height=220, color="#d7263d")


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        f"Good to see you, {context.display_name}",
        "Your personal German plan for today, with one clear next step.",
        eyebrow="Dashboard",
    )

    try:
        data = dashboard_service.get_dashboard(context)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    streak = data.get("streak") or {}
    current_streak = int(streak.get("current_streak", 0) or 0)
    vocab = data.get("vocab") or {}
    next_pair = data.get("next")

    if next_pair:
        module, lesson = next_pair
        with st.container(border=True):
            left, right = st.columns([4, 1], vertical_alignment="center")
            with left:
                st.markdown(f"### Continue: {lesson.get('title', 'Next lesson')}")
                st.caption(
                    f"Module {module.get('module_number')} · {module.get('title')} · "
                    f"{int(lesson.get('estimated_minutes', 10) or 10)} minutes"
                )
            with right:
                if st.button("Open lesson →", key="dash_open_next", type="primary", width="stretch"):
                    st.session_state["ga_selected_lesson"] = str(lesson.get("id"))
                    st.session_state["ga_selected_lesson_level"] = data.get("level")
                    navigation.switch_to("a1_course" if data.get("level") == "A1" else "a2_course")
    else:
        components.empty_state(
            "Your curriculum is loading",
            "Lessons will appear here once the A1/A2 seeds have been applied in Supabase.",
            icon="📚",
        )

    components.metric_cards(
        [
            {
                "label": "Current streak",
                "value": f"{current_streak} day{'s' if current_streak != 1 else ''}",
                "hint": f"Longest: {int(streak.get('longest_streak', 0) or 0)} days",
                "tone": "ok" if current_streak else "",
            },
            {
                "label": "Today",
                "value": f"{data['minutes_today']} min",
                "hint": f"Goal: {data['daily_goal']} minutes",
                "tone": "ok" if data["goal_percent"] >= 100 else "",
            },
            {
                "label": "Vocabulary due",
                "value": str(int(vocab.get("due", 0) or 0)),
                "hint": f"{int(vocab.get('total', 0) or 0)} words saved",
                "tone": "warn" if int(vocab.get("due", 0) or 0) else "",
            },
            {
                "label": "Lessons done",
                "value": f"{data['tree']['completed_lessons']} / {data['tree']['total_lessons']}",
                "hint": f"{data['tree']['completion_percent']}% of {data.get('level')}",
            },
        ]
    )

    components.progress_bar(
        data["goal_percent"],
        label=f"Daily goal · {data['minutes_today']} of {data['daily_goal']} minutes",
    )

    left, right = st.columns([3, 2])
    with left:
        st.markdown("### This week")
        if data.get("series"):
            _activity_chart(data["series"])
        st.caption(
            f"{data['weekly_minutes']} minutes studied in the last 7 days · "
            f"{int((data.get('today') or {}).get('xp', 0) or 0)} XP today"
        )
    with right:
        st.markdown("### Quick practice")
        rows = [
            ("Vocabulary", "vocabulary", "Review due words with SM-2"),
            ("Grammar", "grammar", "Authored topics + AI deep dives"),
            ("Conversation", "conversation", "Role-play everyday German"),
            ("Speaking", "speaking", "Record and get feedback"),
            ("Listening", "listening", "Train your ear"),
            ("Writing", "writing", "Submit a short text"),
        ]
        for row_start in range(0, len(rows), 2):
            columns = st.columns(2)
            for column, (label, key, hint) in zip(columns, rows[row_start : row_start + 2], strict=False):
                with column:
                    if st.button(label, key=f"dash_quick_{key}", width="stretch"):
                        navigation.switch_to(key)
                    st.caption(hint)

    st.markdown("### Achievements")
    achievements = data.get("achievements") or []
    if achievements:
        components.chip_row(
            [str(item.get("title", item.get("code", ""))) for item in achievements[:8]], tone="ok"
        )
        with st.expander("All badges and how to earn them"):
            for item in achievements:
                st.markdown(f"**{item.get('title', '')}** — {item.get('description', '')}")
    else:
        components.empty_state(
            "No badges yet",
            "Complete your first lesson or quiz to start earning achievements.",
            icon="🏅",
        )

    st.divider()
    st.caption(
        f"Learning level: {data.get('level_label', data.get('level'))}. "
        "Change it any time from Profile and Settings."
    )
