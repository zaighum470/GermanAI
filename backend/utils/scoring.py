"""Deterministic answer normalisation and scoring.

AI is never used to decide whether a multiple-choice or fill-in-the-blank
answer is correct. Open-ended answers can additionally receive AI feedback,
but these functions always produce the authoritative score.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

_WHITESPACE = re.compile(r"\s+")
_NON_WORD = re.compile(r"[^\wäöüß\s-]", flags=re.UNICODE)
_ARTICLE = re.compile(r"^(der|die|das|ein|eine|einen|einem|einer)\s+", flags=re.IGNORECASE)

_TRUE_WORDS = {"true", "t", "yes", "y", "richtig", "wahr", "1"}
_FALSE_WORDS = {"false", "f", "no", "n", "falsch", "unwahr", "0"}


def normalise(text: str) -> str:
    """Normalise an answer for comparison without losing German characters."""
    value = unicodedata.normalize("NFC", str(text or "")).strip().lower()
    value = value.replace("ß", "ss")
    value = _NON_WORD.sub(" ", value)
    return _WHITESPACE.sub(" ", value).strip()


def strip_article(text: str) -> str:
    return _ARTICLE.sub("", normalise(text)).strip()


def _alternatives(correct: str) -> list[str]:
    parts = re.split(r"\s*\|\s*|\s*/\s*", str(correct or ""))
    return [part for part in (normalise(p) for p in parts) if part]


def grade_answer(question_type: str, correct_answer: str, answer: str) -> tuple[bool, float]:
    """Return ``(is_correct, fraction_of_points)``.

    ``correct_answer`` may contain alternatives separated by ``|`` or ``/``.
    """
    qtype = (question_type or "").strip().lower()
    given = normalise(answer)
    alternatives = _alternatives(correct_answer)

    if not given:
        return False, 0.0

    if qtype == "true_false":
        canonical = given in _TRUE_WORDS
        if given in _TRUE_WORDS or given in _FALSE_WORDS:
            given = "true" if canonical else "false"
        return (given in alternatives, 1.0 if given in alternatives else 0.0)

    if given in alternatives:
        return True, 1.0

    if qtype == "multiple_choice":
        # Accept an option letter ("b") mapped by the caller to its text, so
        # exact normalised equality is the only correct path here.
        return False, 0.0

    if qtype in {"short_answer", "translate"}:
        best = max((SequenceMatcher(None, given, alt).ratio() for alt in alternatives), default=0.0)
        if best >= 0.86:
            return True, 1.0
        # Accept answers that contain every content word of the reference.
        for alt in alternatives:
            reference_words = [w for w in alt.split() if len(w) > 2]
            if reference_words and all(word in given.split() for word in reference_words):
                return True, 0.85
        return False, round(best * 0.5, 2) if best >= 0.6 else 0.0

    # fill_blank and anything unknown require an exact (normalised) match.
    if qtype == "fill_blank":
        return strip_article(given) in {strip_article(alt) for alt in alternatives}, (
            1.0 if strip_article(given) in {strip_article(alt) for alt in alternatives} else 0.0
        )

    return False, 0.0


@dataclass(frozen=True)
class AttemptScore:
    total_questions: int
    correct_answers: int
    points_earned: float
    points_possible: float
    score_percent: float


def score_attempt(results: list[tuple[bool, float, int]]) -> AttemptScore:
    """Aggregate ``(is_correct, fraction, points)`` tuples into a score."""
    total = len(results)
    correct = sum(1 for is_correct, _, _ in results if is_correct)
    earned = sum(max(0.0, fraction) * points for _, fraction, points in results)
    possible = sum(points for _, _, points in results) or 1
    percent = round((earned / possible) * 100, 2)
    return AttemptScore(
        total_questions=total,
        correct_answers=correct,
        points_earned=round(earned, 2),
        points_possible=float(possible),
        score_percent=max(0.0, min(100.0, percent)),
    )


def grade_to_cefr(percent: float) -> str:
    """Map a placement-test score to a suggested starting level."""
    if percent >= 80:
        return "A2"
    if percent >= 45:
        return "A1"
    return "absolute_beginner"


def grade_label(percent: float) -> str:
    if percent >= 85:
        return "Excellent"
    if percent >= 70:
        return "Good"
    if percent >= 50:
        return "Getting there"
    return "Needs review"
