"""Parse raw study notes, glossaries, or text into structured items."""

from dataclasses import dataclass


@dataclass
class StudyItem:
    term: str
    definition: str
    source: str = ""


def parse_qa_lines(text: str, separator: str = "::", source: str = "") -> list[StudyItem]:
    """Parse lines formatted as `term :: definition` into StudyItem objects."""
    items: list[StudyItem] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or separator not in line:
            continue
        term, definition = line.split(separator, 1)
        term, definition = term.strip(), definition.strip()
        if term and definition:
            items.append(StudyItem(term=term, definition=definition, source=source))
    return items
