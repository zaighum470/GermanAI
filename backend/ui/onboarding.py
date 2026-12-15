"""First-run onboarding: learning plan and explanation preferences."""

from __future__ import annotations

import streamlit as st

from backend.auth import guard
from backend.auth.guard import StudentContext
from backend.ui import components
from backend.utils.errors import GermanAIError


def render(context: StudentContext, *, notice: str = "") -> None:
    st.markdown(
        """
        <div class="brand brand-auth">
          <span class="brand-mark">DE</span>
          <div><strong>GermanAI</strong><span class="brand-sub">Set up your learning plan</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    components.page_header(
        f"Welcome, {context.display_name}",
        "Tell us where you are and what you want to achieve. You can change every answer later.",
        eyebrow="Onboarding",
    )
    if notice:
        st.info(notice)
    components.info_card(
        "Why we ask",
        "Your level shapes the lessons and AI prompts, your daily goal drives the dashboard, "
        "and your explanation language controls whether content appears in English, Urdu or both.",
    )

    prefs = context.preferences
    current = str(prefs.get("current_level_code", "absolute_beginner"))
    target = str(prefs.get("target_level_code", "A2"))
    native = str(prefs.get("native_language", "english"))
    goal = str(prefs.get("learning_goal", "personal_development"))
    minutes = int(prefs.get("daily_minutes", 15) or 15)
    explanation = str(prefs.get("explanation_language", "english"))
    timezone = str(prefs.get("timezone", "UTC"))
    default_name = context.full_name or context.email.split("@")[0].replace(".", " ").title()

    with st.form("onboarding_form"):
        st.markdown("#### About you")
        full_name = st.text_input("Full name", value=default_name, max_chars=120)
        col1, col2 = st.columns(2)
        with col1:
            native_language = st.selectbox(
                "Native language",
                list(components.NATIVE_LABELS),
                index=list(components.NATIVE_LABELS).index(native)
                if native in components.NATIVE_LABELS
                else 0,
                format_func=lambda value: components.NATIVE_LABELS[value],
            )
        with col2:
            timezone_value = st.text_input(
                "Timezone",
                value=timezone,
                help="IANA timezone, for example " + ", ".join(components.TIMEZONE_HINTS),
            )

        st.markdown("#### Your German")
        col1, col2 = st.columns(2)
        with col1:
            current_level = st.selectbox(
                "Where are you now?",
                list(components.CURRENT_LABELS),
                index=list(components.CURRENT_LABELS).index(current)
                if current in components.CURRENT_LABELS
                else 0,
                format_func=lambda value: components.CURRENT_LABELS[value],
            )
        with col2:
            target_level = st.selectbox(
                "Target level",
                list(components.TARGET_LABELS),
                index=list(components.TARGET_LABELS).index(target)
                if target in components.TARGET_LABELS
                else 1,
                format_func=lambda value: components.TARGET_LABELS[value],
            )
        learning_goal = st.selectbox(
            "Why are you learning German?",
            list(components.GOAL_LABELS),
            index=list(components.GOAL_LABELS).index(goal)
            if goal in components.GOAL_LABELS
            else 4,
            format_func=lambda value: components.GOAL_LABELS[value],
        )

        st.markdown("#### Your learning plan")
        col1, col2 = st.columns(2)
        with col1:
            daily_minutes = st.selectbox(
                "Daily study goal",
                components.DAILY_MINUTES,
                index=components.DAILY_MINUTES.index(minutes)
                if minutes in components.DAILY_MINUTES
                else 0,
                format_func=lambda value: components.DAILY_LABELS[value],
            )
        with col2:
            explanation_language = st.selectbox(
                "Explanation language",
                list(components.EXPLANATION_LABELS),
                index=list(components.EXPLANATION_LABELS).index(explanation)
                if explanation in components.EXPLANATION_LABELS
                else 0,
                format_func=lambda value: components.EXPLANATION_LABELS[value],
            )

        submitted = st.form_submit_button(
            "Create my learning plan", type="primary", use_container_width=True
        )

    if submitted:
        try:
            guard.save_onboarding(
                context,
                full_name=full_name,
                native_language=native_language,
                current_level_code=current_level,
                target_level_code=target_level,
                learning_goal=learning_goal,
                daily_minutes=int(daily_minutes),
                explanation_language=explanation_language,
                timezone=timezone_value,
            )
        except GermanAIError as exc:
            st.error(exc.user_message)
        else:
            components.flash("Your learning plan is ready. Welcome to GermanAI!")
            st.rerun()

    st.divider()
    left, right = st.columns([3, 1])
    with left:
        st.caption(
            "Your answers are stored in your own Supabase rows and protected by Row Level Security."
        )
    with right:
        if st.button("Sign out", key="onboarding_signout"):
            from backend.auth import service as auth_service
            from config import get_settings

            auth_service.sign_out(get_settings())
            st.rerun()
