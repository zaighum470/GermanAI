"""Unit tests for offline core utilities: SM-2, scoring, and text validation."""

from __future__ import annotations

import pytest

from backend.utils.errors import AudioValidationError, ValidationError
from backend.utils.scoring import (
    grade_answer,
    grade_label,
    grade_to_cefr,
    normalise,
    score_attempt,
    strip_article,
)
from backend.utils.sm2 import ReviewState, schedule
from backend.utils.validation import (
    clean_text,
    count_words,
    validate_german_text,
    validate_password,
)


def test_sm2_first_repetition_success():
    init = ReviewState()
    result = schedule(init, quality=4)
    assert result.state.repetitions == 1
    assert result.state.interval_days == 1
    assert result.status == "learning"


def test_sm2_second_repetition():
    init = ReviewState(repetitions=1, interval_days=1)
    result = schedule(init, quality=4)
    assert result.state.repetitions == 2
    assert result.state.interval_days == 6


def test_sm2_lapse_resets_interval():
    init = ReviewState(repetitions=3, interval_days=15, ease_factor=2.5)
    result = schedule(init, quality=1)  # failed review
    assert result.state.repetitions == 0
    assert result.state.interval_days == 1
    assert result.state.lapses == 1
    assert result.status == "learning"


def test_normalise_german_characters():
    assert normalise("Groß") == "gross"
    assert normalise("   Mädchen!  ") == "mädchen"
    assert strip_article("der Tisch") == "tisch"
    assert strip_article("eine Katze") == "katze"


def test_grade_answer_exact_and_alternatives():
    is_correct, fraction = grade_answer("multiple_choice", "Apfel", "apfel")
    assert is_correct is True and fraction == 1.0

    is_correct, fraction = grade_answer("fill_blank", "Auto | Wagen", "wagen")
    assert is_correct is True and fraction == 1.0

    is_correct, fraction = grade_answer("true_false", "true", "Richtig")
    assert is_correct is True and fraction == 1.0


def test_grade_to_cefr():
    assert grade_to_cefr(85) == "A2"
    assert grade_to_cefr(55) == "A1"
    assert grade_to_cefr(30) == "absolute_beginner"
    assert grade_label(90) == "Excellent"


def test_score_attempt_aggregation():
    # 3 questions: 1 full (1 pt), 1 half (2 pts = 1 pt), 1 wrong (1 pt)
    tuples = [(True, 1.0, 1), (True, 0.5, 2), (False, 0.0, 1)]
    score = score_attempt(tuples)
    assert score.total_questions == 3
    assert score.correct_answers == 2
    assert score.points_earned == 2.0
    assert score.points_possible == 4.0
    assert score.score_percent == 50.0


def test_validation_helpers():
    assert count_words("Hallo, wie geht es dir heute?") == 6
    clean = clean_text("  Guten Morgen!  ", max_length=20, field="greeting")
    assert clean == "Guten Morgen!"

    with pytest.raises(ValidationError):
        validate_password("short")

    with pytest.raises(ValidationError):
        validate_german_text("Zu kurz", max_length=1000, min_words=5, field="writing")
