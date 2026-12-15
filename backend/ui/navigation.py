"""Grouped, custom navigation for the authenticated app.

Authenticated screens live in ``views/`` rather than Streamlit's special
``pages/`` directory: a ``pages/`` folder activates Streamlit's automatic
multipage navigation, which would render (and link to) every screen before the
auth gate runs. The entrypoint owns authentication and calls
:func:`build_navigation`, so no screen can render before auth and onboarding
are complete.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module

import streamlit as st


@dataclass(frozen=True)
class PageSpec:
    key: str
    module: str
    title: str
    icon: str
    group: str


PAGE_SPECS: tuple[PageSpec, ...] = (
    PageSpec("dashboard", "dashboard", "Dashboard", "🏠", "Start"),
    PageSpec("learning_path", "learning_path", "My Learning Path", "🧭", "Start"),
    PageSpec("a1_course", "a1_course", "A1 German", "🇩🇪", "Courses"),
    PageSpec("a2_course", "a2_course", "A2 German", "🇩🇪", "Courses"),
    PageSpec("grammar", "grammar", "Grammar Academy", "🧱", "Skills"),
    PageSpec("vocabulary", "vocabulary", "Vocabulary Trainer", "🗂️", "Skills"),
    PageSpec("conversation", "conversation", "AI Conversation", "💬", "Skills"),
    PageSpec("speaking", "speaking", "Speaking", "🎙️", "Skills"),
    PageSpec("listening", "listening", "Listening", "🎧", "Skills"),
    PageSpec("reading", "reading", "Reading", "📖", "Skills"),
    PageSpec("writing", "writing", "Writing", "✍️", "Skills"),
    PageSpec("quizzes", "quizzes", "Quizzes and Tests", "📝", "Assess"),
    PageSpec("tutor", "tutor", "AI Personal Tutor", "🎓", "Support"),
    PageSpec("progress", "progress", "My Progress", "📈", "Support"),
    PageSpec("settings", "settings", "Profile and Settings", "⚙️", "Support"),
)

GROUP_ORDER = ("Start", "Courses", "Skills", "Assess", "Support")
_BY_KEY = {spec.key: spec for spec in PAGE_SPECS}
_CACHE: dict[str, st.Page] = {}


def page_choices() -> list[str]:
    """Page keys that the recommendation chain may link to."""
    return list(_BY_KEY)


def _page(key: str) -> st.Page:
    """Build (and cache) one page object so links reuse the same instance."""
    if key not in _CACHE:
        spec = _BY_KEY[key]
        module = import_module(f"views.{spec.module}")
        # Auto-heal a partially imported module left behind by a failed hot-reload
        # (the module object can be cached in sys.modules without `render`).
        if not hasattr(module, "render"):
            import importlib

            module = importlib.reload(module)
        _CACHE[key] = st.Page(
            module.render,
            title=spec.title,
            icon=spec.icon,
            url_path=key.replace("_", "-"),
            default=(key == "dashboard"),
        )
    return _CACHE[key]


def build_navigation() -> st.Page:
    sections: dict[str, list[st.Page]] = {group: [] for group in GROUP_ORDER}
    for spec in PAGE_SPECS:
        sections[spec.group].append(_page(spec.key))
    return st.navigation({group: pages for group, pages in sections.items() if pages})


def switch_to(key: str) -> None:
    """Navigate to a named page from a button or recommendation."""
    if key in _BY_KEY:
        st.switch_page(_page(key))


def page_link(key: str, *, label: str | None = None) -> None:
    if key in _BY_KEY:
        spec = _BY_KEY[key]
        st.page_link(_page(key), label=label or spec.title, icon=spec.icon)
