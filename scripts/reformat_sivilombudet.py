#!/usr/bin/env python3
"""Reformat sivilombudet markdown files from single-line to proper paragraphs.

Many sivilombudet files have all body content on a single line, making them
hard to search with line-based tools (grep context is useless). This script
splits the body text into proper paragraphs based on sentence boundaries and
structural markers.

Can be re-run safely: it only modifies files that have lines longer than
MAX_LINE_LENGTH in the body section.
"""

import re
import sys
from pathlib import Path

MAX_LINE_LENGTH = 500  # Lines longer than this get split

# Patterns that indicate a section/paragraph break
SECTION_MARKERS = [
    r"Ombuds(?:mannens?|et(?:s)?)\s+(?:syn|vurdering|undersøkelse|merknader|konklusjon)",
    r"Sakens?\s+bakgrunn",
    r"Klagen?\s+(?:til|og)\s+ombuds",
    r"Fylkesmannens?\s+(?:vedtak|vurdering|svar|begrunnelse)",
    r"Statsforvalterens?\s+(?:vedtak|vurdering|svar|begrunnelse)",
    r"Kommunens?\s+(?:vedtak|vurdering|svar|begrunnelse)",
    r"Departementets?\s+(?:vedtak|vurdering|svar|begrunnelse|merknader)",
    r"Oppsummering",
    r"Konklusjon",
    r"Forvaltningens?\s+oppfølging",
    r"Undersøkelsene?\s+herfra",
    r"Mitt\s+syn\s+på\s+saken",
    r"\d+\.?\s+(?:Spørsmål|Vurdering|Konklusjon|Bakgrunn)",
]

RE_SECTION = re.compile(
    r"(?<=[.»)\s])\s+(" + "|".join(SECTION_MARKERS) + r")",
    re.IGNORECASE,
)

# Sentence boundary: period/question mark/exclamation/closing quote followed
# by a space and then an uppercase letter, digit, section sign, or opening quote.
# This is the key pattern for breaking up long lines.
RE_SENTENCE_BREAK = re.compile(
    r"([.!?»)])"           # sentence-ending punctuation
    r"(\s+)"               # whitespace
    r"(?=[A-ZÆØÅ«(0-9§])" # next sentence starts with uppercase/digit/§/quote
)

# Specific patterns: "Dato og saksnummer:" at the start
RE_DATO_SAK = re.compile(r"(Dato\s+og\s+saksnummer:.*?)\s+(Skriv ut)")
RE_PUBLISERT = re.compile(r"(Publisert:.*?)\s+(Sist oppdatert:.*?)\s+")

# Em-dash lists: " — " or " – " at the start of a point
RE_DASH_LIST = re.compile(r"\s+(—|–)\s+")


def split_long_line(line: str) -> str:
    """Split a single long line into paragraph-like chunks at sentence boundaries."""
    if len(line) <= MAX_LINE_LENGTH:
        return line

    # First try section markers (strongest signal for paragraph break)
    line = RE_SECTION.sub(r"\n\n\1", line)

    # Then split at sentence boundaries
    # We collect segments and merge short ones
    parts = RE_SENTENCE_BREAK.split(line)

    # RE_SENTENCE_BREAK with groups produces: [text, punct, space, text, punct, space, ...]
    # Reassemble into sentences
    sentences = []
    i = 0
    while i < len(parts):
        if i + 2 < len(parts):
            # text + punctuation + space -> one sentence chunk
            sentences.append(parts[i] + parts[i + 1])
            i += 3
        else:
            sentences.append(parts[i])
            i += 1

    # Now group sentences into paragraphs of reasonable length
    paragraphs = []
    current = ""
    for sent in sentences:
        if not current:
            current = sent
        elif len(current) + len(sent) + 1 < MAX_LINE_LENGTH:
            current = current + " " + sent
        else:
            paragraphs.append(current)
            current = sent
    if current:
        paragraphs.append(current)

    return "\n\n".join(paragraphs)


def reformat_body(text: str) -> str:
    """Split body text into proper paragraphs."""
    # Clean up metadata header line
    text = RE_DATO_SAK.sub(r"\1\n\n\2", text)
    text = RE_PUBLISERT.sub(r"\1\n\2\n\n", text)

    # Turn em-dash lists into actual list items
    text = RE_DASH_LIST.sub(r"\n— ", text)

    # Split each line that's too long
    lines = text.split("\n")
    new_lines = []
    for line in lines:
        if len(line) > MAX_LINE_LENGTH:
            new_lines.append(split_long_line(line))
        else:
            new_lines.append(line)

    text = "\n".join(new_lines)

    # Clean up any triple+ newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def process_file(filepath: Path, dry_run: bool = False) -> bool:
    """Process a single sivilombudet markdown file.

    Returns True if file was modified.
    """
    content = filepath.read_text(encoding="utf-8")

    # Find the --- separator
    lines = content.split("\n")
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

    # Check if any body line exceeds MAX_LINE_LENGTH
    has_long_line = any(len(l) > MAX_LINE_LENGTH for l in body.split("\n"))
    if not has_long_line:
        return False  # Already properly formatted

    # Reformat
    new_body = reformat_body(body)

    # Only write if we actually changed something
    if new_body == body:
        return False

    new_content = "\n".join(header) + "\n\n" + new_body + "\n"

    if dry_run:
        old_lines = len(content.split("\n"))
        new_lines = len(new_content.split("\n"))
        old_max = max(len(l) for l in content.split("\n"))
        new_max = max(len(l) for l in new_content.split("\n"))
        print(f"  {filepath.name}: {old_lines}->{new_lines} lines, max {old_max}->{new_max} chars")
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
