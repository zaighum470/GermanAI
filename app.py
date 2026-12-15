"""GermanAI — Streamlit entrypoint.

Owns the authentication gate, first-run onboarding and grouped navigation. Only
after a valid session and completed onboarding is a page allowed to render.

Run locally with:

    streamlit run app.py
"""

from __future__ import annotations

import logging

import streamlit as st

st.set_page_config(
    page_title="GermanAI — Your Personal German Tutor",
    page_icon="🇩🇪",
    layout="wide",
    initial_sidebar_state="expanded",
)

from backend.auth import guard  # noqa: E402
from backend.auth import service as auth_service  # noqa: E402
from backend.auth.guard import StudentContext  # noqa: E402
from backend.auth.session import load_session  # noqa: E402
from backend.ui import auth_screen, components, navigation, onboarding  # noqa: E402
from backend.ui.theme import inject_global_styles  # noqa: E402
from backend.utils.errors import (  # noqa: E402
    AuthenticationError,
    GermanAIError,
    SessionExpiredError,
)
from backend.utils.logging import configure_logging  # noqa: E402
from config import APP_PHASE, APP_VERSION, get_settings  # noqa: E402

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
inject_global_styles()

SIDEBAR_BRAND = """
<div class="brand">
  <span class="brand-mark">DE</span>
  <div>
    <strong>GermanAI</strong>
    <span class="brand-sub">A1 · A2 personal tutor</span>
  </div>
</div>
"""


def _render_authenticated(context: StudentContext) -> None:
    with st.sidebar:
        st.markdown(SIDEBAR_BRAND, unsafe_allow_html=True)
        st.caption(f"{context.display_name} · {context.email}")
        streak = int((context.streak or {}).get("current_streak", 0) or 0)
        st.markdown(
            f'<div class="sidebar-streak">🔥 {streak}-day streak · '
            f'{int(context.preferences.get("daily_minutes", 15) or 15)} min goal</div>',
            unsafe_allow_html=True,
        )
        components.level_selector(context)
        if not settings.ai_configured:
            st.warning("AI key missing — generation is disabled.", icon="⚠️")

    page = navigation.build_navigation()

    with st.sidebar:
        st.divider()
        if st.button("Sign out", key="ga_sidebar_signout", use_container_width=True):
            auth_service.sign_out(settings)
            st.rerun()
        st.caption(f"v{APP_VERSION} · Phase {APP_PHASE}/10 · {settings.app_env}")

    components.render_flash()
    try:
        page.run()
    except SessionExpiredError as exc:
        st.error(exc.user_message)
        if st.button("Sign in again", key="ga_reauthenticate"):
            auth_service.sign_out(settings)
            st.rerun()
    except AuthenticationError as exc:
        st.error(exc.user_message)
    except GermanAIError as exc:
        st.error(exc.user_message)
    except Exception:  # noqa: BLE001 - last-resort guard for the UI
        logger.exception("Unhandled page error")
        st.error(
            "Something unexpected went wrong on this page. Your work is saved; "
            "please try again or open another section."
        )


def main() -> None:
    if not settings.supabase_configured:
        auth_screen.render_setup(settings)
        return

    if load_session() is None:
        auth_screen.render(settings)
        return

    try:
        context = guard.load_student_context(settings)
    except SessionExpiredError as exc:
        auth_screen.render(settings, notice=exc.user_message)
        return
    except AuthenticationError as exc:
        auth_screen.render(settings, notice=exc.user_message)
        return
    except GermanAIError as exc:
        st.error(exc.user_message)
        st.caption(
            "If this keeps happening, check that the database migrations have been applied "
            "and that your Supabase project is active."
        )
        if st.button("Sign out and start again", key="ga_context_signout"):
            auth_service.sign_out(settings)
            st.rerun()
        return

    if not context.onboarding_completed:
        onboarding.render(context)
        return

    _render_authenticated(context)


main()
