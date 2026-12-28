"""Lightweight spaced-repetition interval helper."""

from dataclasses import dataclass


@dataclass
class ReviewState:
    term: str
    ease_box: int = 1  # 1..5 confidence/interval tier


def next_review_days(state: ReviewState, remembered: bool) -> int:
    """Update box tier in place and return days until next review."""
    if remembered:
        state.ease_box = min(5, state.ease_box + 1)
    else:
        state.ease_box = 1
    intervals = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
    return intervals[state.ease_box]
