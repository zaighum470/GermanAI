"""SM-2 spaced-repetition scheduler.

Pure functions: no database, no Streamlit, fully deterministic and testable.
The database stores the state (ease factor, interval, repetitions, lapses);
this module decides the next state from a review quality grade.

Grades follow the classic SM-2 scale:

=====  ==========================================
0–2    incorrect / very hard (a lapse)
3      correct with serious difficulty
4      correct with some hesitation
5      perfect recall
=====  ==========================================
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

MIN_EASE = 1.30
MAX_EASE = 3.00
DEFAULT_EASE = 2.50
LEARNED_INTERVAL_DAYS = 21


@dataclass(frozen=True)
class ReviewState:
    """Persistent scheduling state for one vocabulary item."""

    ease_factor: float = DEFAULT_EASE
    interval_days: int = 0
    repetitions: int = 0
    lapses: int = 0


@dataclass(frozen=True)
class ReviewOutcome:
    """Result of applying one review grade."""

    state: ReviewState
    quality: int
    due_at: datetime
    status: str  # 'learning' | 'learned'

    @property
    def due_in_days(self) -> int:
        return self.state.interval_days


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def next_ease_factor(ease_factor: float, quality: int) -> float:
    """Classic SM-2 ease-factor update, clamped to the database constraint."""
    q = _clamp(int(quality), 0, 5)
    updated = ease_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    return round(_clamp(updated, MIN_EASE, MAX_EASE), 2)


def schedule(
    state: ReviewState,
    quality: int,
    *,
    now: datetime | None = None,
) -> ReviewOutcome:
    """Apply a review grade and return the next scheduling state."""
    q = _clamp(int(quality), 0, 5)
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)

    ease = next_ease_factor(state.ease_factor, q)

    if q < 3:
        # Lapse: relearn tomorrow, but keep the accumulated ease (bounded).
        repetitions = 0
        interval = 1
        lapses = state.lapses + 1
    else:
        repetitions = state.repetitions + 1
        if repetitions == 1:
            interval = 1
        elif repetitions == 2:
            interval = 6
        else:
            interval = max(1, round(max(state.interval_days, 1) * ease))
        lapses = state.lapses

    interval = _clamp(interval, 1, 365)
    next_state = ReviewState(
        ease_factor=ease,
        interval_days=int(interval),
        repetitions=repetitions,
        lapses=lapses,
    )
    status = "learned" if interval >= LEARNED_INTERVAL_DAYS else "learning"
    return ReviewOutcome(
        state=next_state,
        quality=q,
        due_at=moment + timedelta(days=interval),
        status=status,
    )
