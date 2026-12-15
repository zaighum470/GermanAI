"""Profile and Settings: language preferences, levels, study goals and account security."""

from __future__ import annotations

import streamlit as st

from backend.auth import guard, service as auth_service
from backend.health import run_checks
from backend.ui import components
from backend.utils.errors import GermanAIError
from config import APP_PHASE, APP_VERSION, get_settings


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Profile and Settings",
        "Manage your learning preferences, explanation language, goals, password and system connections.",
        eyebrow="Support",
    )

    settings = get_settings()
    prefs = context.preferences

    tab_profile, tab_prefs, tab_security, tab_system = st.tabs(
        ["Profile", "Learning preferences", "Security", "System health"]
    )

    with tab_profile:
        st.markdown("#### Personal information")
        with st.form("form_profile_name"):
            full_name = st.text_input("Full name", value=context.full_name, max_chars=120)
            email_display = st.text_input("Email", value=context.email, disabled=True)
            submitted = st.form_submit_button("Save changes", type="primary")

        if submitted:
            try:
                guard.save_display_name(context, full_name)
            except GermanAIError as exc:
                st.error(exc.user_message)
            else:
                components.flash("Display name updated.")
                st.rerun()

    with tab_prefs:
        st.markdown("#### Study preferences")
        current_level = str(prefs.get("current_level_code", "absolute_beginner"))
        target_level = str(prefs.get("target_level_code", "A2"))
        native_lang = str(prefs.get("native_language", "english"))
        goal = str(prefs.get("learning_goal", "personal_development"))
        minutes = int(prefs.get("daily_minutes", 15) or 15)
        explanation = str(prefs.get("explanation_language", "english"))
        timezone_val = str(prefs.get("timezone", "UTC"))

        with st.form("form_preferences"):
            col1, col2 = st.columns(2)
            with col1:
                cur_idx = (
                    list(components.CURRENT_LABELS).index(current_level)
                    if current_level in components.CURRENT_LABELS
                    else 0
                )
                new_current = st.selectbox(
                    "Current German level",
                    list(components.CURRENT_LABELS),
                    index=cur_idx,
                    format_func=lambda k: components.CURRENT_LABELS[k],
                )
                tgt_idx = (
                    list(components.TARGET_LABELS).index(target_level)
                    if target_level in components.TARGET_LABELS
                    else 1
                )
                new_target = st.selectbox(
                    "Target German level",
                    list(components.TARGET_LABELS),
                    index=tgt_idx,
                    format_func=lambda k: components.TARGET_LABELS[k],
                )
                goal_idx = (
                    list(components.GOAL_LABELS).index(goal)
                    if goal in components.GOAL_LABELS
                    else 4
                )
                new_goal = st.selectbox(
                    "Primary motivation",
                    list(components.GOAL_LABELS),
                    index=goal_idx,
                    format_func=lambda k: components.GOAL_LABELS[k],
                )

            with col2:
                min_idx = (
                    components.DAILY_MINUTES.index(minutes)
                    if minutes in components.DAILY_MINUTES
                    else 0
                )
                new_minutes = st.selectbox(
                    "Daily study target",
                    components.DAILY_MINUTES,
                    index=min_idx,
                    format_func=lambda k: components.DAILY_LABELS[k],
                )
                exp_idx = (
                    list(components.EXPLANATION_LABELS).index(explanation)
                    if explanation in components.EXPLANATION_LABELS
                    else 0
                )
                new_explanation = st.selectbox(
                    "Explanation language",
                    list(components.EXPLANATION_LABELS),
                    index=exp_idx,
                    format_func=lambda k: components.EXPLANATION_LABELS[k],
                )
                new_tz = st.text_input(
                    "Timezone",
                    value=timezone_val,
                    help="e.g. Europe/Berlin, Asia/Karachi, America/New_York",
                )

            nat_idx = (
                list(components.NATIVE_LABELS).index(native_lang)
                if native_lang in components.NATIVE_LABELS
                else 0
            )
            new_native = st.selectbox(
                "Native language",
                list(components.NATIVE_LABELS),
                index=nat_idx,
                format_func=lambda k: components.NATIVE_LABELS[k],
            )

            pref_submitted = st.form_submit_button("Update learning preferences", type="primary")

        if pref_submitted:
            try:
                guard.save_preferences(
                    context,
                    native_language=new_native,
                    current_level_code=new_current,
                    target_level_code=new_target,
                    learning_goal=new_goal,
                    daily_minutes=new_minutes,
                    explanation_language=new_explanation,
                    timezone=new_tz,
                )
            except GermanAIError as exc:
                st.error(exc.user_message)
            else:
                components.flash("Learning preferences saved.")
                st.rerun()

    with tab_security:
        st.markdown("#### Change password")
        with st.form("form_change_password"):
            new_pw = st.text_input("New password", type="password", key="sec_new_pw")
            confirm_pw = st.text_input("Confirm new password", type="password", key="sec_confirm_pw")
            pw_submitted = st.form_submit_button("Update password", type="primary")

        if pw_submitted:
            if new_pw != confirm_pw:
                st.error("Passwords do not match.")
            else:
                try:
                    msg = auth_service.update_password(new_pw, settings)
                except GermanAIError as exc:
                    st.error(exc.user_message)
                else:
                    components.flash(msg)
                    st.rerun()

        st.divider()
        st.markdown("#### Session")
        st.caption("Sign out clears all cached credentials and active state from this browser tab.")
        if st.button("Sign out", key="btn_security_signout"):
            auth_service.sign_out(settings)
            st.rerun()

    with tab_system:
        st.markdown("#### Environment and service health")
        st.caption(f"GermanAI version {APP_VERSION} · Phase {APP_PHASE}/10 · Environment: {settings.app_env}")

        if st.button("Run connectivity checks", key="btn_run_health"):
            with st.spinner("Checking endpoints…"):
                checks = run_checks(settings)
                for check in checks:
                    status_class = "ok" if check.ok else "warn"
                    st.markdown(
                        f"<div class='status-card {status_class}'><span class='dot'></span><div>"
                        f"<strong>{check.name.upper()}</strong>"
                        f"<span>{check.detail} ({check.latency_ms}ms)</span></div></div>",
                        unsafe_allow_html=True,
                    )

        with st.expander("Redacted system configuration"):
            summary = settings.redacted_summary()
            st.table(
                {
                    "Parameter": list(summary.keys()),
                    "Value": [str(v) for v in summary.values()],
                }
            )
