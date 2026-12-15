"""Vocabulary trainer: browse, save, and review with SM-2."""

from __future__ import annotations

from typing import Any

import streamlit as st

from backend.services import vocabulary_service
from backend.ui import components
from backend.utils.errors import GermanAIError

REVEAL_KEY = "ga_vocab_reveal"


def _display_word(item: dict[str, Any]) -> str:
    article = str(item.get("article") or "").strip()
    word = str(item.get("german_word") or "").strip()
    return f"{article} {word}".strip() if article else word


def _word_card(item: dict[str, Any], *, context, key: str, student_state: dict | None = None) -> None:
    st.markdown(
        f"""
        <div class="word-card">
          <div class="word">{_display_word(item)}</div>
          <div class="meta">{str(item.get("part_of_speech", "")).title()} - {item.get("category", "")}</div>
          <div class="meaning"><strong>{item.get('english_meaning', '')}</strong></div>
          <div class="meaning">{item.get('urdu_meaning', '')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if item.get("plural_form"):
        st.caption(f"Plural: die {item['plural_form']}")
    if item.get("example_sentence"):
        st.caption(f"_{item['example_sentence']}_ â€” {item.get('example_translation_en', '')}")
    if student_state:
        st.markdown(
            components.chip(str(student_state.get("status", "saved")).title(), "ok")
            + components.chip("Favourite", "warn")
            if student_state.get("is_favorite")
            else components.chip(str(student_state.get("status", "saved")).title(), "ok"),
            unsafe_allow_html=True,
        )
    components.speak_button(str(item.get("german_word", "")), key=key, label="Listen")
    if st.button("Save word", key=f"save_{key}", width="stretch"):
        components.run_action(
            lambda: vocabulary_service.add_word(context, str(item["id"])),
            success="Word saved. It is now in your review deck.",
        )


def _browse_tab(context, level: str) -> None:
    try:
        categories = ["All categories", *vocabulary_service.categories(context, level)]
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    columns = st.columns([2, 1])
    with columns[0]:
        search = st.text_input(
            "Search German, English or Urdu",
            key=f"vocab_search_{level}",
            placeholder="e.g. Bahnhof, station, Ø§Ø³Ù¹ÛŒØ´Ù†",
        )
    with columns[1]:
        category = st.selectbox("Category", categories, key=f"vocab_category_{level}")

    try:
        words = vocabulary_service.browse(
            context,
            level_code=level,
            search=search,
            category=None if category == "All categories" else category,
        )
    except GermanAIError as exc:
        st.error(exc.user_message)
        return

    if not words:
        components.empty_state(
            "No matching words",
            "Try a different search term or choose another category.",
            icon="ðŸ”",
        )
        return
    st.caption(f"{len(words)} words - showing the first 60")
    rows = words[:60]
    for start in range(0, len(rows), 2):
        columns = st.columns(2)
        for offset, item in enumerate(rows[start : start + 2]):
            with columns[offset]:
                with st.container(border=True):
                    _word_card(
                        item,
                        context=context,
                        key=f"browse_{level}_{item['id']}",
                        student_state=item.get("student_state"),
                    )


def _review_tab(context) -> None:
    try:
        due = vocabulary_service.review_queue(context, limit=20)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not due:
        components.empty_state(
            "Nothing due right now",
            "Add words from the Browse tab, or come back when your next review is due.",
            icon="âœ…",
        )
        return

    word = due[0]
    vocab = word.get("vocabulary") or {}
    st.caption(f"{len(due)} word(s) due - showing the most urgent one.")
    st.markdown(
        f"""
        <div class="review-card">
          <div class="meta">{str(vocab.get('category', '')).title()}</div>
          <div class="german">{_display_word(vocab)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    components.speak_button(
        str(vocab.get("german_word", "")), key=f"review_{word['id']}", label="ðŸ”Š Hear it"
    )

    if not st.session_state.get(REVEAL_KEY):
        if st.button("Show meaning", key="vocab_reveal", type="primary", width="stretch"):
            st.session_state[REVEAL_KEY] = True
            st.rerun()
        return

    st.markdown(f"**{vocab.get('english_meaning', '')}**")
    if vocab.get("urdu_meaning"):
        components.urdu_block(str(vocab["urdu_meaning"]))
    if vocab.get("example_sentence"):
        st.caption(f"_{vocab['example_sentence']}_ â€” {vocab.get('example_translation_en', '')}")

    st.markdown("**How well did you remember it?**")
    grades = [
        ("Again", 1, "Forgot it"),
        ("Hard", 3, "Struggled"),
        ("Good", 4, "Remembered"),
        ("Easy", 5, "Instant"),
    ]
    columns = st.columns(4)
    for column, (label, quality, hint) in zip(columns, grades, strict=False):
        with column:
            if st.button(label, key=f"grade_{quality}_{word['id']}", width="stretch"):
                try:
                    outcome = vocabulary_service.review(context, word, quality)
                except GermanAIError as exc:
                    st.error(exc.user_message)
                else:
                    st.session_state[REVEAL_KEY] = False
                    scheduled = outcome["outcome"]
                    components.flash(
                        f"Recorded. Next review in {scheduled.state.interval_days} day(s) "
                        f"({scheduled.status})."
                    )
                    st.rerun()
            st.caption(hint)


def _my_words_tab(context) -> None:
    stats = vocabulary_service.stats(context)
    components.metric_cards(
        [
            {"label": "Saved", "value": str(stats.get("total", 0)), "hint": "Total words"},
            {"label": "Learning", "value": str(stats.get("learning", 0)), "hint": "In rotation"},
            {"label": "Learned", "value": str(stats.get("learned", 0)), "hint": "Mature cards", "tone": "ok"},
            {"label": "Due", "value": str(stats.get("due", 0)), "hint": "Ready to review", "tone": "warn"},
        ]
    )
    favorites_only = st.toggle("Favourites only", key="vocab_favorites_only")
    try:
        words = vocabulary_service.my_words(context, favorites_only=favorites_only)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not words:
        components.empty_state("No saved words", "Save words from the Browse tab to build your deck.", icon="ðŸ—‚ï¸")
        return

    for word in words:
        vocab = word.get("vocabulary") or {}
        with st.container(border=True):
            columns = st.columns([4, 1, 1])
            with columns[0]:
                st.markdown(f"**{_display_word(vocab)}** â€” {vocab.get('english_meaning', '')}")
                st.caption(
                    f"{str(word.get('status', 'learning')).title()} - "
                    f"ease {float(word.get('ease_factor', 2.5) or 2.5):.1f} - "
                    f"next in {int(word.get('interval_days', 0) or 0)} day(s)"
                )
            with columns[1]:
                favorite = bool(word.get("is_favorite"))
                if st.button(
                    "â˜…" if favorite else "â˜†",
                    key=f"fav_{word['id']}",
                    help="Toggle favourite",
                    width="stretch",
                ):
                    components.run_action(
                        lambda: vocabulary_service.toggle_favorite(context, word),
                        success="Favourite updated.",
                    )
            with columns[2]:
                if st.button("Remove", key=f"remove_{word['id']}", width="stretch"):
                    components.run_action(
                        lambda: vocabulary_service.remove_word(context, str(word["id"])),
                        success="Word removed from your deck.",
                    )


def _ai_tab(context, level: str) -> None:
    st.caption(
        "Ask the AI tutor for extra words in a category. These are suggestions for self-study; "
        "save the authored words from Browse to review them with SM-2."
    )
    columns = st.columns([2, 1])
    with columns[0]:
        category = st.text_input(
            "Category", value="Reisen", key=f"vocab_ai_category_{level}"
        )
    with columns[1]:
        count = st.slider("How many words?", 4, 12, 8, key=f"vocab_ai_count_{level}")
    if st.button("Generate extra words", key=f"vocab_ai_go_{level}", type="primary"):
        if not components.require_ai():
            return
        try:
            with st.spinner("Collecting wordsâ€¦"):
                st.session_state[f"ga_vocab_ai_{level}"] = vocabulary_service.generate_extra_words(
                    context, level=level, category=category, count=count
                )
        except GermanAIError as exc:
            st.error(exc.user_message)

    result = st.session_state.get(f"ga_vocab_ai_{level}")
    if result:
        st.markdown(f"### {result.get('category', category)} - {result.get('level', level)}")
        for index, item in enumerate(result.get("items") or []):
            with st.expander(_display_word(item)):
                st.markdown(f"**{item.get('english_meaning', '')}**")
                if item.get("urdu_meaning"):
                    components.urdu_block(str(item["urdu_meaning"]))
                if item.get("example_sentence"):
                    st.caption(
                        f"_{item['example_sentence']}_ - {item.get('example_translation_en', '')}"
                    )
                components.speak_button(
                    str(item.get("german_word", "")),
                    key=f"vocab_ai_{level}_{index}",
                    label="Listen",
                )


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Vocabulary Trainer",
        "Build a personal deck and review it with SM-2 spaced repetition so words stay in memory.",
        eyebrow="Skills",
    )
    level = components.active_level(context)
    browse, review, mine, ai = st.tabs(["Browse", "Review due", "My words", "AI extras"])
    with browse:
        _browse_tab(context, level)
    with review:
        _review_tab(context)
    with mine:
        _my_words_tab(context)
    with ai:
        _ai_tab(context, level)
