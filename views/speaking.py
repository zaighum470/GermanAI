"""Speaking practice with Groq Whisper transcription and AI feedback."""

from __future__ import annotations

import streamlit as st

from backend.services import speaking_service
from backend.ui import components
from backend.utils.errors import GermanAIError
from config import get_settings


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Speaking",
        "Record a short answer, get a transcript, grammar feedback and optional pronunciation scores.",
        eyebrow="Skills",
    )
    level = components.active_level(context)
    prompts = speaking_service.prompts(level)
    if not prompts:
        components.empty_state(
            "No speaking prompts",
            "The speaking library could not be loaded. Check curriculum/speaking_prompts.json.",
            icon="ðŸŽ™ï¸",
        )
        return

    labels = [str(item.get("prompt", "Prompt")) for item in prompts]
    choice = st.selectbox("Choose a task", labels, key=f"speaking_prompt_{level}")
    prompt = prompts[labels.index(choice)]

    with st.container(border=True):
        st.markdown(f"**{prompt.get('prompt', '')}**")
        kind = str(prompt.get("type", "guided")).replace("_", " ").title()
        st.caption(f"{kind} - speak for about 20-45 seconds")
        tips = prompt.get("tips") or []
        if tips:
            st.markdown("\n".join(f"- {tip}" for tip in tips))
        with st.expander("Show the model answer"):
            st.markdown(str(prompt.get("expected", "")))
            components.speak_button(
                str(prompt.get("expected", "")),
                key=f"speaking_model_{prompt.get('slug')}",
                label="ðŸ”Š Hear the model answer",
            )

    settings = get_settings()
    if not settings.ai_configured:
        st.warning("Speaking feedback needs **GROQ_API_KEY**.")
    if not speaking_service.pronunciation_enabled():
        st.caption(
            "Pronunciation scoring is optional and currently off. Add Azure Speech credentials "
            "to enable phoneme-level feedback; transcription and grammar feedback still work."
        )

    recording = st.audio_input(
        "Record your answer",
        key=f"speaking_audio_{level}_{prompt.get('slug')}",
        disabled=not settings.ai_configured,
    )
    result_key = f"ga_speaking_result_{level}_{prompt.get('slug')}"
    if recording is not None and st.button(
        "Evaluate my speaking", key="speaking_evaluate", type="primary"
    ):
        if not components.require_ai():
            return
        data = recording.getvalue()
        try:
            with st.spinner("Transcribing and evaluatingâ€¦"):
                st.session_state[result_key] = speaking_service.evaluate(
                    context,
                    level=level,
                    prompt=prompt,
                    audio=data,
                    filename=components.audio_filename(data),
                )
        except GermanAIError as exc:
            st.error(exc.user_message)

    result = st.session_state.get(result_key)
    if result:
        st.divider()
        st.markdown("### Feedback")
        st.markdown("#### Transcript")
        st.markdown(f"> {result.get('transcript') or '_(nothing recognised)_'}")
        if result.get("score") is not None:
            components.metric_cards(
                [
                    {
                        "label": "Combined score",
                        "value": f"{int(result['score'])}%",
                        "hint": "Grammar + pronunciation",
                        "tone": "ok" if int(result["score"]) >= 70 else "warn",
                    }
                ]
            )
        pronunciation = result.get("pronunciation")
        if pronunciation:
            st.markdown("#### Pronunciation")
            columns = st.columns(3)
            for column, (label, field) in zip(
                columns,
                [
                    ("Accuracy", "accuracy"),
                    ("Fluency", "fluency"),
                    ("Completeness", "completeness"),
                ],
                strict=False,
            ):
                with column:
                    st.metric(label, f"{float(pronunciation.get(field, 0) or 0):.0f}%")
            st.caption(f"Provider: {pronunciation.get('provider', 'azure')}")

        components.render_writing_evaluation(
            result.get("evaluation") or {}, context, key_prefix="speaking"
        )

    st.divider()
    st.markdown("### Recent attempts")
    try:
        history = speaking_service.history(context, limit=10)
    except GermanAIError as exc:
        st.error(exc.user_message)
        return
    if not history:
        st.caption("Your speaking attempts will appear here after your first evaluation.")
    for attempt in history:
        created = str(attempt.get("created_at", ""))[:16].replace("T", " ")
        with st.expander(
            f"{created} - {attempt.get('exercise_type', 'speaking')} - "
            f"score {attempt.get('score', 'â€”')}"
        ):
            st.markdown(f"**Task:** {attempt.get('prompt_text', '')}")
            st.markdown(f"**Transcript:** {attempt.get('transcript', '')}")
            feedback = attempt.get("grammar_feedback") or {}
            if feedback.get("strengths_en"):
                st.caption("Strengths: " + str(feedback["strengths_en"]))
            if feedback.get("next_steps_en"):
                st.caption("Next steps: " + str(feedback["next_steps_en"]))
