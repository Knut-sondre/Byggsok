#!/usr/bin/env python3
"""Remove HTML scraping artifacts from PBL tolkningsuttalelser markdown files.

Removes:
- "Aktiver Javascript i din nettleser..." line
- Duplicated "Mottaker:" + recipient name block
- Duplicated "Vår referanse:" + reference number block
- "Tolkningsuttalelse | Dato:" metadata noise
- Excessive blank lines
"""

import os
import re

PBL_DIR = os.path.join(os.path.dirname(__file__), "..", "tolkningsuttalelser", "pbl")


def clean_file(path: str) -> bool:
    """Clean a single file. Returns True if modified."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    original = text

    # Remove "Aktiver Javascript" line (both bokmål and nynorsk variants)
    text = re.sub(
        r"\n\s*Aktiver Javascript i [^\n]*regjeringen\.no\s*\n",
        "\n",
        text,
    )

    # Find --- separator position
    dash_pos = text.find("\n---\n")
    if dash_pos == -1:
        dash_pos = text.find("\n---")

    if dash_pos >= 0:
        after_dash = text[dash_pos:]
        # Remove "Mottaker:" + next line (recipient name)
        after_dash = re.sub(r"\nMottaker:\s*\n[^\n]*\n", "\n", after_dash)
        # Remove " Vår referanse:" + blank + reference number
        after_dash = re.sub(r"\n\s*Vår referanse:\s*\n\s*\n[^\n]*\n", "\n", after_dash)
        # Remove "Tolkningsuttalelse | " or "Tolkningsuttalelse\n|"
        after_dash = re.sub(r"\nTolkningsuttalelse\s*\n?\|\s*\n", "\n", after_dash)
        # Remove "Dato: DD.MM.YYYY" line (already in metadata)
        after_dash = re.sub(r"\nDato:\s*\d{1,2}\.\d{2}\.\d{4}\s*\n", "\n", after_dash)
        # Collapse sequences of 4+ blank lines to 2
        after_dash = re.sub(r"\n{4,}", "\n\n\n", after_dash)
        text = text[:dash_pos] + after_dash

    # Collapse excessive blank lines after ---
    text = re.sub(r"(---)\n{3,}", r"\1\n\n", text)

    if text != original:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return True
    return False


def main():
    cleaned = 0
    total = 0
    for fname in sorted(os.listdir(PBL_DIR)):
        if not fname.endswith(".md") or fname == "README.md":
            continue
        total += 1
        path = os.path.join(PBL_DIR, fname)
        if clean_file(path):
            cleaned += 1

    print(f"Cleaned {cleaned}/{total} PBL files")


if __name__ == "__main__":
    main()
