"""Generate flashcards and multiple-choice questions from StudyItem entries."""

import random
from dataclasses import dataclass

from quizforge.parser import StudyItem


@dataclass
class Flashcard:
    front: str
    back: str


@dataclass
class MCQ:
    question: str
    options: list[str]
    answer: str


def build_flashcards(items: list[StudyItem]) -> list[Flashcard]:
    """Convert StudyItem entries into front/back flashcards."""
    return [Flashcard(front=item.term, back=item.definition) for item in items]


def build_mcqs(items: list[StudyItem], seed: int | None = None) -> list[MCQ]:
    """Build simple multiple-choice questions using other items as distractors."""
    rng = random.Random(seed)
    definitions = [item.definition for item in items]
    questions: list[MCQ] = []

    for item in items:
        distractors = [d for d in definitions if d != item.definition]
        rng.shuffle(distractors)
        options = [item.definition, *distractors[:3]]
        rng.shuffle(options)
        questions.append(
            MCQ(
                question=f"What best defines '{item.term}'?",
                options=options,
                answer=item.definition,
            )
        )
    return questions
