#!/usr/bin/env python3
"""Reformat sivilombudet markdown files from single-line to proper paragraphs.

Many sivilombudet files have all body content on a single line, making them
hard to search with line-based tools (grep context is useless). This script
splits the body text into proper paragraphs based on sentence boundaries and
structural markers.
"""

import re
import sys
from pathlib import Path

# Patterns that indicate a section/paragraph break
SECTION_MARKERS = [
    r"(?:Ombuds(?:mannens?|et(?:s)?)\s+(?:syn|vurdering|undersøkelse|merknader|konklusjon))",
    r"(?:Sakens?\s+bakgrunn)",
    r"(?:Klagen?\s+(?:til|og)\s+ombuds)",
    r"(?:Fylkesmannens?\s+(?:vedtak|vurdering|svar|begrunnelse))",
    r"(?:Statsforvalterens?\s+(?:vedtak|vurdering|svar|begrunnelse))",
    r"(?:Kommunens?\s+(?:vedtak|vurdering|svar|begrunnelse))",
    r"(?:Departementets?\s+(?:vedtak|vurdering|svar|begrunnelse|merknader))",
    r"(?:Oppsummering)",
    r"(?:Konklusjon)",
    r"(?:Forvaltningens?\s+oppfølging)",
    r"(?:Undersøkelsene?\s+herfra)",
    r"(?:Mitt\s+syn\s+på\s+saken)",
    r"(?:\d+\.?\s+(?:Spørsmål|Vurdering|Konklusjon|Bakgrunn))",
]

RE_SECTION = re.compile(
    r"(?<=[.»)\s])\s+(" + "|".join(SECTION_MARKERS) + r")",
    re.IGNORECASE,
)

# Double space after sentence-ending punctuation often indicates paragraph
RE_DOUBLE_SENTENCE = re.compile(r"([.!?»):])\s{2,}(?=[A-ZÆØÅ«(0-9§])")

# Specific patterns: "Dato og saksnummer:" at the start
RE_DATO_SAK = re.compile(r"(Dato\s+og\s+saksnummer:.*?)\s+(Skriv ut)")
RE_PUBLISERT = re.compile(r"(Publisert:.*?)\s+(Sist oppdatert:.*?)\s+")

# Em-dash lists: " — " or " – " at the start of a point
RE_DASH_LIST = re.compile(r"\s+(—|–)\s+")


def reformat_body(text: str) -> str:
    """Split a single-line body text into proper paragraphs."""
    # First, insert breaks before major section headers
    text = RE_SECTION.sub(r"\n\n\1", text)

    # Split on double-space sentence boundaries
    text = RE_DOUBLE_SENTENCE.sub(r"\1\n\n", text)

    # Clean up metadata header line
    text = RE_DATO_SAK.sub(r"\1\n\n\2", text)
    text = RE_PUBLISERT.sub(r"\1\n\2\n\n", text)

    # Turn em-dash lists into actual list items
    text = RE_DASH_LIST.sub(r"\n— ", text)

    # Clean up any triple+ newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def process_file(filepath: Path, dry_run: bool = False) -> bool:
    """Process a single sivilombudet markdown file.

    Returns True if file was modified.
    """
    content = filepath.read_text(encoding="utf-8")
    lines = content.split("\n")

    # Only process files with the known single-line format:
    # Lines 1-9ish: header/metadata, Line 10/11: entire body
    if len(lines) > 15:
        return False  # Already has reasonable formatting

    # Find the --- separator
    sep_idx = None
    for i, line in enumerate(lines):
        if line.strip() == "---":
            sep_idx = i
            break

    if sep_idx is None:
        return False

    # Everything after --- is body
    header = lines[: sep_idx + 1]
    body_lines = lines[sep_idx + 1 :]
    body = "\n".join(body_lines).strip()

    if not body:
        return False

    # Check if body is essentially one big line (< 5 lines for > 1000 chars)
    body_line_count = len([l for l in body.split("\n") if l.strip()])
    if body_line_count > 10:
        return False  # Already reasonably formatted

    if len(body) < 500:
        return False  # Too short to bother

    # Reformat
    new_body = reformat_body(body)

    # Only write if we actually changed something
    if new_body == body:
        return False

    new_content = "\n".join(header) + "\n\n" + new_body + "\n"

    if dry_run:
        old_lines = len(content.split("\n"))
        new_lines = len(new_content.split("\n"))
        print(f"  {filepath.name}: {old_lines} -> {new_lines} lines")
        return True

    filepath.write_text(new_content, encoding="utf-8")
    return True


def main():
    dry_run = "--dry-run" in sys.argv

    somb_dir = Path("tolkningsuttalelser/sivilombudet")
    if not somb_dir.exists():
        somb_dir = Path(__file__).parent.parent / "tolkningsuttalelser" / "sivilombudet"

    files = sorted(somb_dir.glob("somb_*.md"))
    print(f"Found {len(files)} sivilombudet files")

    modified = 0
    for f in files:
        if process_file(f, dry_run=dry_run):
            modified += 1

    action = "Would reformat" if dry_run else "Reformatted"
    print(f"{action} {modified}/{len(files)} files")


if __name__ == "__main__":
    main()
