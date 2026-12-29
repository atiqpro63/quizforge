"""Offline-first study material parser for QuizForge.

Converts Markdown notes, CSV glossaries, TXT glossaries, and plain study text
into a uniform list of structured dictionaries using only Python's standard
library.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path


def _make_item(
    term: str,
    definition: str,
    source_type: str,
    section: str = "",
) -> dict[str, str]:
    """Create a standardized structured study item dictionary.

    Args:
        term: The concept, heading, or question.
        definition: The explanation, body text, or answer.
        source_type: Origin format ("markdown", "csv", "txt", or "text").
        section: Optional heading/category name.

    Returns:
        A dictionary containing cleaned string fields.
    """
    return {
        "term": term.strip(),
        "definition": definition.strip(),
        "section": section.strip(),
        "source_type": source_type,
    }


def parse_markdown_notes(text: str) -> list[dict[str, str]]:
    """Parse Markdown notes into structured study items.

    Supports:
    - Headings (`# Title`, `## Topic`) to track the current section.
    - Bold key-value bullets or lines such as `- **Term**: Definition`.
    - Plain `Term: Definition` bullet lines such as `- Term: Definition`.
    - Regular heading + paragraph pairs when no explicit key-value line appears.

    Args:
        text: Raw Markdown notes content.

    Returns:
        A list of structured item dictionaries.
    """
    if not text or not text.strip():
        return []

    items: list[dict[str, str]] = []
    current_section = ""
    pending_lines: list[str] = []

    def _flush_pending() -> None:
        if current_section and pending_lines:
            body = " ".join(pending_lines).strip()
            if body:
                items.append(_make_item(current_section, body, "markdown", current_section))
        pending_lines.clear()

    bold_kv_pattern = re.compile(r"^(?:[-*+]\s+)?\*\*(.+?)\*\*\s*[:\-–]\s*(.+)$")
    bullet_kv_pattern = re.compile(r"^[-*+]\s+([^:]+?)\s*:\s+(.+)$")

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Detect Markdown headings
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            _flush_pending()
            current_section = heading_match.group(2).strip()
            continue

        # Detect "**Term**: Definition" (with or without bullet marker)
        bold_match = bold_kv_pattern.match(line)
        if bold_match:
            pending_lines.clear()
            items.append(
                _make_item(
                    bold_match.group(1),
                    bold_match.group(2),
                    "markdown",
                    current_section,
                )
            )
            continue

        # Detect "- Term: Definition"
        bullet_kv_match = bullet_kv_pattern.match(line)
        if bullet_kv_match:
            pending_lines.clear()
            items.append(
                _make_item(
                    bullet_kv_match.group(1),
                    bullet_kv_match.group(2),
                    "markdown",
                    current_section,
                )
            )
            continue

        # Otherwise collect as section body text
        clean_line = re.sub(r"^[-*+]\s+", "", line)
        pending_lines.append(clean_line)

    _flush_pending()
    return items


def parse_csv_glossary(text: str) -> list[dict[str, str]]:
    """Parse a CSV glossary into structured study items.

    Recognizes common header names (`term`/`definition`, `question`/`answer`,
    `word`/`meaning`) case-insensitively, with an optional `section` or
    `category` column. If no matching header is found, the first two columns
    are used as `term` and `definition`.

    Args:
        text: Raw CSV text content.

    Returns:
        A list of structured item dictionaries.
    """
    if not text or not text.strip():
        return []

    items: list[dict[str, str]] = []
    reader = csv.reader(io.StringIO(text.strip()))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return []

    first_row_lower = [cell.strip().lower() for cell in rows[0]]
    term_headers = {"term", "word", "concept", "question", "key"}
    def_headers = {"definition", "meaning", "description", "answer", "value"}
    section_headers = {"section", "category", "topic"}

    term_idx = 0
    def_idx = 1
    section_idx: int | None = None
    start_row = 0

    found_term = next((i for i, h in enumerate(first_row_lower) if h in term_headers), None)
    found_def = next((i for i, h in enumerate(first_row_lower) if h in def_headers), None)
    found_section = next((i for i, h in enumerate(first_row_lower) if h in section_headers), None)

    if found_term is not None and found_def is not None:
        term_idx = found_term
        def_idx = found_def
        section_idx = found_section
        start_row = 1

    for row in rows[start_row:]:
        if max(term_idx, def_idx) >= len(row):
            continue
        term = row[term_idx].strip()
        definition = row[def_idx].strip()
        section = row[section_idx].strip() if section_idx is not None and section_idx < len(row) else ""
        if term and definition:
            items.append(_make_item(term, definition, "csv", section))

    return items


def parse_txt_glossary(text: str) -> list[dict[str, str]]:
    """Parse a plain-text glossary into structured study items.

    Supports lines separated by `:`, ` - `, ` = `, or tabs. Blank lines and
    comment lines starting with `#` are skipped.

    Args:
        text: Raw plain-text glossary content.

    Returns:
        A list of structured item dictionaries.
    """
    if not text or not text.strip():
        return []

    items: list[dict[str, str]] = []
    separators = [":", " - ", " = ", "\t"]

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        for sep in separators:
            if sep in line:
                term, definition = line.split(sep, 1)
                if term.strip() and definition.strip():
                    items.append(_make_item(term, definition, "txt"))
                break

    return items


def parse_study_text(text: str) -> list[dict[str, str]]:
    """Parse general study text into structured study items.

    Handles:
    - `Q:` / `A:` question-answer pairs.
    - `Term: Definition` lines.
    - Plain sentences/paragraphs as fallback items.

    Args:
        text: Raw study text content.

    Returns:
        A list of structured item dictionaries.
    """
    if not text or not text.strip():
        return []

    items: list[dict[str, str]] = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    i = 0
    while i < len(lines):
        line = lines[i]

        # Handle Q: ... followed by A: ...
        if re.match(r"^Q\s*:\s*", line, flags=re.IGNORECASE):
            question = re.sub(r"^Q\s*:\s*", "", line, flags=re.IGNORECASE).strip()
            answer = ""
            if i + 1 < len(lines) and re.match(r"^A\s*:\s*", lines[i + 1], flags=re.IGNORECASE):
                answer = re.sub(r"^A\s*:\s*", "", lines[i + 1], flags=re.IGNORECASE).strip()
                i += 1
            if question and answer:
                items.append(_make_item(question, answer, "text"))
            i += 1
            continue

        # Handle simple "Term: Definition" line
        if ":" in line:
            term, definition = line.split(":", 1)
            if term.strip() and definition.strip():
                items.append(_make_item(term, definition, "text"))
            i += 1
            continue

        # Fallback: treat a standalone sentence/statement as an item
        words = line.split()
        label = " ".join(words[:3]) + ("..." if len(words) > 3 else "")
        items.append(_make_item(label, line, "text"))
        i += 1

    return items


def parse_file(file_path: str | Path) -> list[dict[str, str]]:
    """Read a local study file and parse it based on its extension.

    Supported extensions: `.md`, `.markdown`, `.csv`, and `.txt`.

    Args:
        file_path: Path to the local input file.

    Returns:
        A list of structured item dictionaries.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file extension is not supported.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    content = path.read_text(encoding="utf-8")
    ext = path.suffix.lower()

    if ext in {".md", ".markdown"}:
        return parse_markdown_notes(content)
    if ext == ".csv":
        return parse_csv_glossary(content)
    if ext == ".txt":
        return parse_txt_glossary(content)

    raise ValueError(f"Unsupported file type: {ext}. Use .md, .csv, or .txt.")