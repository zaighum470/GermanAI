"""Reusable Streamlit UI building blocks.

Pages import these helpers so spacing, wording and error handling stay
consistent. Everything here is streamlit-specific; business logic lives in
``backend/services``.
"""

from __future__ import annotations

import html
import logging
from typing import Any, Callable

import streamlit as st

from backend.auth.guard import (
    CURRENT_LEVELS,
    DAILY_MINUTES,
    EXPLANATION_LANGUAGES,
    LEARNING_GOALS,
    NATIVE_LANGUAGES,
    StudentContext,
)
from backend.utils.errors import AuthenticationError, GermanAIError
from backend.utils.validation import count_words

logger = logging.getLogger(__name__)

LEVEL_CHOICES = ("A1", "A2")
LEVEL_LABELS = {"absolute_beginner": "Absolute beginner", "A1": "A1 · Beginner", "A2": "A2 · Elementary"}
CURRENT_LABELS = {
    "absolute_beginner": "Absolute beginner — no German yet",
    "A1": "A1 — I know the basics",
    "A2": "A2 — I can handle simple conversations",
}
TARGET_LABELS = {"A1": "A1 certificate", "A2": "A2 certificate"}
NATIVE_LABELS = {"english": "English", "urdu": "Urdu", "other": "Other"}
GOAL_LABELS = {
    "study": "Study in Germany",
    "work": "Work in Germany",
    "immigration": "Immigration / daily life",
    "goethe_exam": "Goethe / telc exam",
    "personal_development": "Personal interest",
}
DAILY_LABELS = {15: "15 minutes", 30: "30 minutes", 45: "45 minutes", 60: "60 minutes"}
EXPLANATION_LABELS = {"english": "English only", "urdu": "Urdu only", "both": "English + Urdu"}
TIMEZONE_HINTS = (
    "Europe/Berlin",
    "Europe/London",
    "Asia/Karachi",
    "Asia/Kolkata",
    "Asia/Dubai",
    "America/New_York",
    "UTC",
)


# --------------------------------------------------------------------------- #
# Context and errors
# --------------------------------------------------------------------------- #
def current_context() -> StudentContext:
    """Load the signed-in student or stop with a friendly message."""
    from backend.auth.guard import require_context

    try:
        return require_context()
    except AuthenticationError as exc:
        st.error(exc.user_message)
        st.caption("Your session may have expired. Reload the page or sign in again from Profile and Settings.")
        st.stop()
    except GermanAIError as exc:
        st.error(exc.user_message)
        st.stop()


def run_action(
    action: Callable[[], Any],
    *,
    success: str | None = None,
    spinner: str | None = None,
    rerun: bool = True,
) -> Any:
    """Run an action, show domain errors, flash success and rerun by default."""
    try:
        if spinner:
            with st.spinner(spinner):
                result = action()
        else:
            result = action()
    except GermanAIError as exc:
        st.error(exc.user_message)
        return None
    except Exception:  # noqa: BLE001 - never show a raw traceback to a student
        logger.exception("Unexpected UI action failure")
        st.error("Something unexpected went wrong. Please try again.")
        return None
    if success:
        flash(success)
    if rerun:
        st.rerun()
    return result


def require_ai() -> bool:
    from config import get_settings

    if not get_settings().ai_configured:
        st.warning(
            "AI features are not configured. Add **GROQ_API_KEY** to `.env` or Streamlit "
            "secrets to enable generation, feedback and conversation."
        )
        return False
    return True


# --------------------------------------------------------------------------- #
# Flash messages
# --------------------------------------------------------------------------- #
FLASH_KEY = "ga_flash"


def flash(message: str, kind: str = "success") -> None:
    st.session_state.setdefault(FLASH_KEY, []).append((kind, message))


def render_flash() -> None:
    messages = st.session_state.pop(FLASH_KEY, [])
    for kind, message in messages:
        if kind == "error":
            st.error(message)
        elif kind == "warning":
            st.warning(message)
        else:
            st.success(message)


# --------------------------------------------------------------------------- #
# Typography and layout
# --------------------------------------------------------------------------- #
def page_header(title: str, subtitle: str = "", *, eyebrow: str = "") -> None:
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    safe_eyebrow = html.escape(eyebrow)
    eyebrow_html = f'<span class="eyebrow">{safe_eyebrow}</span>' if eyebrow else ""
    subtitle_html = f'<p class="page-sub">{safe_subtitle}</p>' if subtitle else ""
    st.markdown(
        f"""
        <section class="page-head">
          {eyebrow_html}
          <h1>{safe_title}</h1>
          {subtitle_html}
        </section>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, caption: str = "") -> None:
    st.markdown(f"### {title}")
    if caption:
        st.caption(caption)


def metric_cards(items: list[dict[str, Any]]) -> None:
    """Render a responsive row of metric cards.

    Each item: ``{"label": ..., "value": ..., "hint": ..., "tone": "ok|warn"}``.
    """
    if not items:
        return
    columns = st.columns(len(items))
    for column, item in zip(columns, items, strict=False):
        tone = str(item.get("tone", ""))
        label = html.escape(str(item.get("label", "")))
        value = html.escape(str(item.get("value", "")))
        hint = html.escape(str(item.get("hint", "")))
        with column:
            st.markdown(
                f"""
                <div class="metric-card {tone}">
                  <span class="metric-label">{label}</span>
                  <span class="metric-value">{value}</span>
                  <span class="metric-hint">{hint}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


def progress_bar(percent: int | float, *, label: str = "") -> None:
    value = max(0, min(100, int(round(float(percent or 0)))))
    label_html = f'<span class="progress-label">{html.escape(label)}</span>' if label else ""
    st.markdown(
        f"""
        <div class="progress-block">
          {label_html}
          <div class="progress-track"><div class="progress-fill" style="width:{value}%"></div></div>
          <span class="progress-value">{value}%</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chip(text: str, tone: str = "") -> str:
    return f'<span class="chip {tone}">{html.escape(str(text))}</span>'


def chip_row(items: list[str], tone: str = "") -> None:
    if items:
        st.markdown(
            '<div class="chip-row">' + "".join(chip(item, tone) for item in items) + "</div>",
            unsafe_allow_html=True,
        )


def score_chip(score: float | int | None) -> str:
    if score is None:
        return chip("Not scored")
    value = float(score)
    tone = "ok" if value >= 70 else ("warn" if value >= 50 else "bad")
    return chip(f"{value:.0f}%", tone)


def empty_state(title: str, body: str, *, icon: str = "✦") -> None:
    st.markdown(
        f"""
        <div class="empty-state">
          <span class="empty-icon">{html.escape(icon)}</span>
          <strong>{html.escape(title)}</strong>
          <p>{html.escape(body)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def info_card(title: str, body: str) -> None:
    st.markdown(
        f"""
        <div class="info-card">
          <strong>{html.escape(title)}</strong>
          <p>{html.escape(body)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- #
# Language-aware content
# --------------------------------------------------------------------------- #
def show_urdu(context: StudentContext) -> bool:
    return context.explanation_language in {"urdu", "both"}


def show_english(context: StudentContext) -> bool:
    return context.explanation_language in {"english", "both"}


def urdu_block(text: str) -> None:
    cleaned = html.escape(str(text or "")).replace("\n", "<br>")
    st.markdown(f'<div class="urdu-text" dir="rtl">{cleaned}</div>', unsafe_allow_html=True)


def bilingual(en: str, ur: str, context: StudentContext) -> None:
    language = context.explanation_language
    if language in {"english", "both"} and en:
        st.markdown(en)
    if language in {"urdu", "both"} and ur:
        urdu_block(ur)


def active_level(context: StudentContext, *, key: str = "ga_active_level") -> str:
    """Return the practice level chosen in the sidebar, without a widget.

    The sidebar owns the single ``level_selector`` widget. Pages must call this
    helper instead of rendering their own selectbox: Streamlit raises
    ``StreamlitDuplicateElementKey`` when two widgets share one key in a run.
    """
    value = st.session_state.get(key)
    if value not in LEVEL_CHOICES:
        default = context.effective_level if context.effective_level in LEVEL_CHOICES else "A1"
        st.session_state[key] = default
        value = default
    return str(value)


def level_selector(context: StudentContext, *, key: str = "ga_active_level", label: str = "Practice level") -> str:
    """Render the one level selector; call this once, from the sidebar."""
    active_level(context, key=key)
    return str(st.selectbox(label, LEVEL_CHOICES, key=key))


def selected_choice(options: list[Any], *, key: str, label: str) -> Any:
    if key not in st.session_state or st.session_state[key] not in options:
        st.session_state[key] = options[0]
    return st.selectbox(label, options, key=key)


# --------------------------------------------------------------------------- #
# Audio
# --------------------------------------------------------------------------- #
def speak_button(text: str, *, key: str, label: str = "Listen") -> None:
    """Render a click-to-generate audio control.

    Audio is generated only after an explicit button click and runs in a
    background thread so the rest of the page stays responsive. The player
    appears once generation finishes.
    """
    from backend.audio import tts

    cleaned = " ".join(str(text or "").split())
    if not cleaned:
        return

    pending_key = f"ga_audio_pending_{key}"
    audio_key_state = f"ga_audio_ready_{key}"

    if st.button(label, key=f"speak_{key}", help="Generate German audio for this text"):
        try:
            job_key = tts.start_synthesis(cleaned)
            # Fast path: already cached.
            cached_now = tts.get_cached_audio(job_key)
            if cached_now:
                st.session_state[audio_key_state] = cached_now
                st.session_state.pop(pending_key, None)
            else:
                st.session_state[pending_key] = job_key
                st.session_state.pop(audio_key_state, None)
        except GermanAIError as exc:
            st.error(exc.user_message)
            return

    job_key = st.session_state.get(pending_key)
    if not job_key:
        cached = st.session_state.get(audio_key_state)
        if cached:
            st.audio(cached, format="audio/mp3")
        return

    # Poll the background job without blocking the whole page.
    @st.fragment(run_every="1s")
    def _poll_audio() -> None:
        current = st.session_state.get(pending_key)
        if not current:
            cached_ready = st.session_state.get(audio_key_state)
            if cached_ready:
                st.audio(cached_ready, format="audio/mp3")
            return
        error = tts.get_cached_error(current)
        if error:
            st.session_state.pop(pending_key, None)
            st.error(error)
            return
        audio = tts.get_cached_audio(current)
        if audio:
            st.session_state[audio_key_state] = audio
            st.session_state.pop(pending_key, None)
            st.audio(audio, format="audio/mp3")
            return
        if tts.is_inflight(current):
            st.caption("Preparing audio...")
        else:
            # No inflight job, no audio, no error: allow retry.
            st.session_state.pop(pending_key, None)
            st.caption("Audio could not be prepared. Click the button to try again.")

    _poll_audio()


def audio_filename(data: bytes, fallback: str = "recording.wav") -> str:
    if data.startswith(b"RIFF"):
        return "recording.wav"
    if data.startswith(b"\x1aE\xdf\xa3"):
        return "recording.webm"
    if data.startswith(b"OggS"):
        return "recording.ogg"
    if data.startswith(b"ID3") or data[:1] == b"\xff":
        return "recording.mp3"
    return fallback


# --------------------------------------------------------------------------- #
# Question rendering
# --------------------------------------------------------------------------- #
def question_input(
    question: dict[str, Any],
    *,
    key: str,
    index: int = 0,
) -> str:
    """Render one generated or authored question and return the raw answer."""
    prompt = str(question.get("prompt") or f"Question {index + 1}")
    options = [str(option) for option in (question.get("options") or []) if str(option).strip()]
    qtype = str(question.get("question_type") or "short_answer")
    if qtype == "true_false" and not options:
        options = ["Richtig", "Falsch"]
    if options:
        choice = st.radio(prompt, options, index=None, key=f"{key}_{index}")
        return str(choice) if choice is not None else ""
    return str(st.text_input(prompt, key=f"{key}_{index}"))


def render_results(graded: list[dict[str, Any]]) -> None:
    for index, item in enumerate(graded, start=1):
        is_correct = bool(item.get("is_correct"))
        icon = "✅" if is_correct else "❌"
        answer = str(item.get("answer") or "—")
        correct = str(item.get("correct_answer") or "")
        st.markdown(f"**{index}. {icon} {html.escape(str(item.get('prompt', '')))}**")
        st.caption(f"Your answer: {answer}")
        if not is_correct and correct:
            st.caption(f"Correct answer: {correct}")
        explanation = str(item.get("explanation") or "")
        if explanation:
            st.caption(explanation)


def word_count_hint(text: str, *, minimum: int = 20) -> None:
    count = count_words(text)
    tone = "ok" if count >= minimum else "warn"
    st.markdown(chip(f"{count} words · target {minimum}+", tone), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# AI feedback rendering
# --------------------------------------------------------------------------- #
def render_writing_evaluation(
    evaluation: dict[str, Any],
    context: StudentContext,
    *,
    key_prefix: str = "writing",
) -> None:
    """Render a WritingEvaluation dict (also used for speaking transcripts)."""
    score = int(evaluation.get("score", 0) or 0)
    cefr = str(evaluation.get("cefr_estimate", "") or "")
    metric_cards(
        [
            {
                "label": "Overall score",
                "value": f"{score}%",
                "hint": "Holistic, level-aware",
                "tone": "ok" if score >= 70 else ("warn" if score >= 50 else ""),
            },
            {
                "label": "CEFR estimate",
                "value": cefr or "—",
                "hint": "Based on this submission",
            },
        ]
    )

    corrected = str(evaluation.get("corrected_text") or "").strip()
    if corrected:
        st.markdown("#### Corrected version")
        st.markdown(
            f"<div class='info-card'><p>{html.escape(corrected).replace(chr(10), '<br>')}</p></div>",
            unsafe_allow_html=True,
        )

    mistakes = evaluation.get("mistakes") or []
    if mistakes:
        st.markdown("#### Mistakes to review")
        for index, mistake in enumerate(mistakes):
            kind = str(mistake.get("type", "grammar")).replace("_", " ").title()
            st.markdown(
                f"<div class='mistake-card'><span class='wrong'>✗ {html.escape(str(mistake.get('original', '')))}</span>"
                f"<span class='right'>✓ {html.escape(str(mistake.get('correction', '')))}</span>"
                f"<p><strong>{html.escape(kind)}:</strong> {html.escape(str(mistake.get('explanation_en', '')))}</p></div>",
                unsafe_allow_html=True,
            )
            if show_urdu(context) and mistake.get("explanation_ur"):
                urdu_block(str(mistake["explanation_ur"]))

    improved = str(evaluation.get("improved_text") or "").strip()
    if improved:
        with st.expander("A more natural version"):
            st.markdown(improved)

    suggestions = evaluation.get("vocabulary_suggestions") or []
    if suggestions:
        st.markdown("#### Vocabulary upgrades")
        for item in suggestions:
            st.markdown(f"**{item.get('german', '')}** — {item.get('english', '')}")
            if item.get("reason"):
                st.caption(str(item["reason"]))

    strengths = str(evaluation.get("strengths_en") or "").strip()
    next_steps = str(evaluation.get("next_steps_en") or "").strip()
    if strengths or next_steps:
        columns = st.columns(2)
        with columns[0]:
            st.markdown("**What works**")
            st.write(strengths or "—")
        with columns[1]:
            st.markdown("**Next steps**")
            st.write(next_steps or "—")
    note = str(evaluation.get("teacher_note_en") or "").strip()
    if note:
        st.success(note)
