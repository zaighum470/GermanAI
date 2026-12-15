"""Optional phoneme-level pronunciation assessment (Azure Speech)."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass

import httpx

from backend.utils.logging import get_logger
from config import Settings

logger = get_logger(__name__)


@dataclass(frozen=True)
class PronunciationResult:
    score: float
    accuracy: float
    fluency: float
    completeness: float
    provider: str = "azure"
    words: list[dict] | None = None

    def as_details(self) -> dict:
        return {
            "provider": self.provider,
            "score": self.score,
            "accuracy": self.accuracy,
            "fluency": self.fluency,
            "completeness": self.completeness,
            "words": self.words or [],
        }


def is_enabled(settings: Settings) -> bool:
    return (
        settings.pronunciation_provider == "azure"
        and bool(settings.azure_speech_key.get_secret_value().strip())
        and bool(settings.azure_speech_region.strip())
    )


def assess(
    audio: bytes,
    expected_text: str,
    *,
    settings: Settings,
    language: str = "de-DE",
) -> PronunciationResult | None:
    """Score pronunciation against a reference text.

    Returns ``None`` when the provider is not configured or the request fails,
    because pronunciation scoring is an optional enhancement — STT plus grammar
    feedback remain the core speaking experience.
    """
    if not is_enabled(settings) or not expected_text.strip():
        return None

    region = settings.azure_speech_region.strip()
    url = (
        f"https://{region}.stt.speech.microsoft.com/speech/recognition/"
        f"conversation/cognitiveservices/v1?language={language}"
    )
    assessment = {
        "ReferenceText": expected_text.strip(),
        "GradingSystem": "HundredMark",
        "Granularity": "Phoneme",
        "EnableMiscue": True,
        "Dimension": "Comprehensive",
    }
    headers = {
        "Ocp-Apim-Subscription-Key": settings.azure_speech_key.get_secret_value().strip(),
        "Content-Type": "audio/wav; codecs=audio/pcm",
        "Pronunciation-Assessment": base64.b64encode(
            json.dumps(assessment).encode("utf-8")
        ).decode("ascii"),
        "Accept": "application/json",
    }
    try:
        response = httpx.post(url, headers=headers, content=audio, timeout=30.0)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:  # noqa: BLE001
        logger.info("Azure pronunciation assessment failed: %s", type(exc).__name__)
        return None

    best = (payload.get("NBest") or [{}])[0]
    scores = best.get("PronunciationAssessment") or {}
    if not scores:
        return None
    words = [
        {
            "word": word.get("Word"),
            "accuracy": word.get("PronunciationAssessment", {}).get("AccuracyScore"),
            "error": word.get("PronunciationAssessment", {}).get("ErrorType"),
        }
        for word in (best.get("Words") or [])
        if word.get("Word")
    ]
    return PronunciationResult(
        score=float(scores.get("PronScore", 0) or 0),
        accuracy=float(scores.get("AccuracyScore", 0) or 0),
        fluency=float(scores.get("FluencyScore", 0) or 0),
        completeness=float(scores.get("CompletenessScore", 0) or 0),
        words=words,
    )
