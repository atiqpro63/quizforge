"""Export flashcards and quizzes to JSON or Markdown."""

import json
from dataclasses import asdict
from pathlib import Path

from quizforge.generator import MCQ, Flashcard



def to_json(cards: list[Flashcard], mcqs: list[MCQ], out_path: Path) -> None:
    """Write flashcards and MCQs to a JSON file."""
    payload = {
        "flashcards": [asdict(c) for c in cards],
        "mcqs": [asdict(q) for q in mcqs],
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def to_markdown(cards: list[Flashcard], mcqs: list[MCQ]) -> str:
    """Render flashcards and MCQs as readable Markdown."""
    lines = ["# QuizForge Deck", "", "## Flashcards"]
    for i, c in enumerate(cards, 1):
        lines.append(f"{i}. **{c.front}** — {c.back}")

    lines.extend(["", "## Multiple Choice"])
    for i, q in enumerate(mcqs, 1):
        lines.append(f"{i}. {q.question}")
        for opt in q.options:
            lines.append(f"   - {opt}")
        lines.append(f"   - *Answer:* {q.answer}")
    return "\n".join(lines)
