"""UI theming helpers (Streamlit-specific)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import streamlit as st

_STYLES_PATH = Path(__file__).resolve().parents[2] / "assets" / "styles" / "main.css"


@lru_cache(maxsize=1)
def load_css() -> str:
    try:
        return _STYLES_PATH.read_text(encoding="utf-8")
    except OSError:
        return ""


def inject_global_styles() -> None:
    css = load_css()
    if css:
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
