"""CLI entry point for quizforge."""

import argparse
from pathlib import Path

from quizforge.exporters import to_json, to_markdown
from quizforge.generator import build_flashcards, build_mcqs
from quizforge.parser import parse_qa_lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate study decks offline.")
    parser.add_argument(
        "input_file", type=Path, help="Path to text file with term :: definition lines"
    )
    parser.add_argument("--out-json", type=Path, help="Optional JSON output path")
    parser.add_argument("--out-md", type=Path, help="Optional Markdown output path")
    args = parser.parse_args()

    raw_text = args.input_file.read_text(encoding="utf-8")
    items = parse_qa_lines(raw_text, source=str(args.input_file))
    cards = build_flashcards(items)
    mcqs = build_mcqs(items, seed=42)

    if args.out_json:
        to_json(cards, mcqs, args.out_json)
    if args.out_md:
        args.out_md.write_text(to_markdown(cards, mcqs), encoding="utf-8")
    if not args.out_json and not args.out_md:
        print(to_markdown(cards, mcqs))


if __name__ == "__main__":
    main()
