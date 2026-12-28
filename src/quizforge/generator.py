"""Offline helpers for building quizzes from question and answer pairs.

The generator uses a mapping whose keys are prompts and whose values are
answers. It does not call a language model or any network service.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from typing import TypeAlias

StudyMaterial: TypeAlias = Mapping[str, str]
Flashcard: TypeAlias = dict[str, str]
MultipleChoiceQuestion: TypeAlias = dict[str, str | list[str]]


def _normalize_material(study_material: StudyMaterial) -> list[tuple[str, str]]:
    """Validate and normalize prompt/answer pairs from a mapping."""
    if not isinstance(study_material, Mapping):
        raise TypeError("study_material must be a mapping of prompts to answers")

    pairs: list[tuple[str, str]] = []
    for prompt, answer in study_material.items():
        if not isinstance(prompt, str) or not isinstance(answer, str):
            raise TypeError("every prompt and answer must be a string")

        prompt = prompt.strip()
        answer = answer.strip()
        if not prompt or not answer:
            raise ValueError("prompts and answers cannot be empty")
        pairs.append((prompt, answer))
    return pairs


def generate_flashcards(study_material: StudyMaterial) -> list[Flashcard]:
    """Return flashcards from a mapping of front text to back text.

    Input order is preserved. Leading and trailing whitespace is removed from
    each side. An empty mapping returns an empty list.
    """
    return [
        {"front": prompt, "back": answer}
        for prompt, answer in _normalize_material(study_material)
    ]


def generate_mcqs(
    study_material: StudyMaterial,
    *,
    count: int | None = None,
    choices: int = 4,
    seed: int | None = 0,
) -> list[MultipleChoiceQuestion]:
    """Build multiple-choice questions from prompt/answer pairs.

    Each mapping key becomes a question and its value is the correct answer.
    Other distinct answers in the mapping are used as distractors, so the
    function never invents content. Questions contain between two and
    ``choices`` options depending on how many distinct answers are available.

    Args:
        study_material: Mapping of question prompts to correct answers.
        count: Maximum number of questions to return, or ``None`` for all.
        choices: Desired maximum options per question; must be at least two.
        seed: Seed for reproducible sampling and option order. Defaults to 0.

    Returns:
        A list of dictionaries with ``question``, ``options``, and ``answer``.
        Returns an empty list when there are fewer than two distinct answers.

    Raises:
        TypeError: If the input is not a mapping, contains non-string text, or
            ``count``/``choices`` has the wrong type.
        ValueError: If a prompt or answer is blank, ``count`` is negative, or
            ``choices`` is less than two.
    """
    if count is not None:
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError("count must be an integer or None")
        if count < 0:
            raise ValueError("count cannot be negative")

    if isinstance(choices, bool) or not isinstance(choices, int):
        raise TypeError("choices must be an integer")
    if choices < 2:
        raise ValueError("choices must be at least 2")

    pairs = _normalize_material(study_material)
    unique_answers = list(dict.fromkeys(answer for _, answer in pairs))
    if len(unique_answers) < 2 or count == 0:
        return []

    rng = random.Random(seed)
    if count is not None and count < len(pairs):
        pairs = rng.sample(pairs, count)

    option_count = min(choices, len(unique_answers))
    questions: list[MultipleChoiceQuestion] = []
    for prompt, correct_answer in pairs:
        distractors = [answer for answer in unique_answers if answer != correct_answer]
        selected_distractors = rng.sample(distractors, option_count - 1)
        options = [correct_answer, *selected_distractors]
        rng.shuffle(options)
        questions.append(
            {
                "question": prompt,
                "options": options,
                "answer": correct_answer,
            }
        )

    return questions
