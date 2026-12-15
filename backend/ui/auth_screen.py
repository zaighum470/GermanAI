"""Sign-in, registration and password-reset screens (pre-navigation)."""

from __future__ import annotations

import streamlit as st

from backend.auth import service as auth_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from config import APP_VERSION, Settings

BRAND_HTML = """
<div class="brand brand-auth">
  <span class="brand-mark">DE</span>
  <div>
    <strong>GermanAI</strong>
    <span class="brand-sub">A1 · A2 personal tutor</span>
  </div>
</div>
"""

HERO_HTML = """
<section class="hero hero-auth">
  <span class="eyebrow">Learn German with an AI tutor</span>
  <h1>German<span class="hero-accent">AI</span></h1>
  <p class="hero-sub">
    A complete A1 and A2 course: authored lessons, spaced-repetition vocabulary,
    grammar coaching, role-play conversation, speaking feedback and exam practice.
    Explanations in English, Urdu, or both.
  </p>
  <div class="pill-row">
    <span class="pill">CEFR A1 + A2</span>
    <span class="pill">SM-2 reviews</span>
    <span class="pill">9 AI learning tools</span>
    <span class="pill">Private by RLS</span>
  </div>
</section>
"""


def render(settings: Settings, *, notice: str = "") -> None:
    st.markdown(BRAND_HTML, unsafe_allow_html=True)
    st.markdown(HERO_HTML, unsafe_allow_html=True)
    if notice:
        st.info(notice)
    if not settings.ai_configured:
        st.warning(
            "AI features are not configured yet. You can sign in, but generation and feedback "
            "will be unavailable until **GROQ_API_KEY** is added to the environment or secrets."
        )

    sign_in_tab, sign_up_tab, reset_tab = st.tabs(
        ["Sign in", "Create account", "Forgot password"]
    )

    with sign_in_tab:
        st.markdown("#### Welcome back")
        with st.form("sign_in_form"):
            email = st.text_input("Email", key="signin_email", autocomplete="email")
            password = st.text_input(
                "Password", type="password", key="signin_password", autocomplete="current-password"
            )
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if submitted:
            try:
                outcome = auth_service.sign_in(email, password, settings)
            except GermanAIError as exc:
                st.error(exc.user_message)
            else:
                if outcome.signed_in:
                    st.session_state.pop("ga_flash", None)
                    components.flash("Welcome back. Let's keep learning.")
                    st.rerun()
                else:
                    st.info(outcome.message)
        st.caption("Your session stays in this browser tab. Sign out from Profile and Settings.")

    with sign_up_tab:
        st.markdown("#### Create your account")
        with st.form("sign_up_form"):
            full_name = st.text_input("Full name", key="signup_name", autocomplete="name")
            new_email = st.text_input("Email", key="signup_email", autocomplete="email")
            new_password = st.text_input(
                "Password", type="password", key="signup_password", autocomplete="new-password"
            )
            confirm = st.text_input(
                "Confirm password",
                type="password",
                key="signup_confirm",
                autocomplete="new-password",
            )
            submitted = st.form_submit_button(
                "Create account", type="primary", use_container_width=True
            )
        st.caption("Use at least 8 characters with a letter and a number.")
        if submitted:
            if new_password != confirm:
                st.error("The two passwords do not match.")
            else:
                try:
                    outcome = auth_service.sign_up(new_email, new_password, full_name, settings)
                except GermanAIError as exc:
                    st.error(exc.user_message)
                else:
                    if outcome.signed_in:
                        components.flash("Your account is ready. Let's set up your learning plan.")
                        st.rerun()
                    else:
                        st.info(outcome.message)
                        st.session_state["ga_pending_email"] = new_email.strip().lower()

        pending_email = str(st.session_state.get("ga_pending_email", ""))
        with st.expander("Resend the confirmation email"):
            with st.form("resend_form"):
                resend_email = st.text_input("Email", value=pending_email, key="resend_email")
                resend = st.form_submit_button("Resend confirmation")
            if resend:
                try:
                    message = auth_service.resend_confirmation(resend_email, settings)
                except GermanAIError as exc:
                    st.error(exc.user_message)
                else:
                    st.success(message)

    with reset_tab:
        st.markdown("#### Reset your password")
        st.caption(
            "We will send a reset link through Supabase Auth. The link opens the redirect URL "
            "configured in your Supabase project."
        )
        with st.form("reset_form"):
            reset_email = st.text_input("Email", key="reset_email", autocomplete="email")
            submitted = st.form_submit_button("Send reset link", use_container_width=True)
        if submitted:
            try:
                message = auth_service.request_password_reset(reset_email, settings)
            except GermanAIError as exc:
                st.error(exc.user_message)
            else:
                st.success(message)

    st.caption(f"GermanAI v{APP_VERSION} · {settings.app_env} · Supabase Auth + Row Level Security")


def render_setup(settings: Settings) -> None:
    """Shown when Supabase credentials are missing, instead of a broken login."""
    st.markdown(BRAND_HTML, unsafe_allow_html=True)
    st.markdown(
        """
        <section class="hero hero-auth">
          <span class="eyebrow">Setup required</span>
          <h1>Almost ready</h1>
          <p class="hero-sub">
            GermanAI needs a Supabase project before students can sign in. Add the URL and
            publishable (anon) key, run the SQL migrations, then reload this page.
          </p>
        </section>
        """,
        unsafe_allow_html=True,
    )
    missing = settings.missing_required()
    st.warning("Missing configuration: **" + "**, **".join(missing) + "**")
    st.markdown(
        """
        #### 1. Create the database
        1. Create a project at [supabase.com](https://supabase.com).
        2. Open the SQL editor and run, in order:
           `database/migrations/0001_initial_schema.sql`,
           `database/migrations/0002_rls_policies.sql`,
           `database/migrations/0003_learning_functions.sql`.
        3. Apply the curriculum seeds: `database/seeds/a1.sql`, then `database/seeds/a2.sql`.

        #### 2. Add credentials
        - Local: copy `.env.example` to `.env` and set `SUPABASE_URL`,
          `SUPABASE_ANON_KEY` and `GROQ_API_KEY`.
        - Streamlit Community Cloud: add the same keys in **App settings → Secrets**.

        Use the **anon/publishable** key only. Never paste the service-role or a
        `sb_secret_…` key into this app: it would bypass Row Level Security.
        """
    )
    with st.expander("Configuration diagnostics"):
        summary = settings.redacted_summary()
        st.table(
            {
                "Setting": list(summary.keys()),
                "Value": [
                    "✅ set" if value is True else ("—" if value is False else str(value))
                    for value in summary.values()
                ],
            }
        )
