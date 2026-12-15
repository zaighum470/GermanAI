"""A2 course browser."""

from __future__ import annotations

import streamlit as st

from backend.services import content_library
from backend.ui import components, course_page


def render() -> None:
    context = components.current_context()
    components.render_flash()
    course_page.render_course(context, "A2")
    st.caption(f"Level reference: {content_library.level_label('A2')} screen · authored curriculum.")
