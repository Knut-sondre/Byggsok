"""Build consolidated QA packages for Fase 3 chapters.

Produces a single markdown file per QA task that contains all the
lovtekst + DiBK-veiledning needed to do the task in claude.ai without
filesystem access. The packages are written to tasks/qa-packages/.

Usage: python3 scripts/build_qa_packages.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SECTIONS_JSON = REPO / "data" / "lovdata_cache" / "tek17_sections.json"
VEILEDNING = REPO / "data" / "veiledning" / "Tek-17"
OUTPUT_DIR = REPO / "tasks" / "qa-packages"


def load_sections_by_numbers(numbers: list[str]) -> dict:
    with SECTIONS_JSON.open() as f:
        data = json.load(f)
    return {s["number"]: s for s in data["sections"] if s["number"] in numbers}


def collect_veiledning(chapter: int) -> list[Path]:
    """Return all .md veiledning files for a chapter, sorted naturally."""
    files: list[Path] = []
    for path in sorted(VEILEDNING.glob(f"tek17-{chapter}-*")):
        if path.is_file() and path.suffix == ".md":
            files.append(path)
        elif path.is_dir():
            for f in sorted(path.glob("*.md")):
                files.append(f)
            for f in sorted(path.glob("*.yaml")):
                files.append(f)
    return files


def natural_section_order(chapter: int) -> list[str]:
    """Return section numbers in natural order (14-1, 14-2, ..., 14-10)."""
    with SECTIONS_JSON.open() as f:
        data = json.load(f)
    prefix = f"{chapter}-"
    nums = [s["number"] for s in data["sections"] if s["number"].startswith(prefix)]

    def sort_key(n: str) -> tuple[int, int]:
        parts = n.split("-")
        return (int(parts[0]), int(parts[1]))

    return sorted(nums, key=sort_key)


def write_package(name: str, chapters: list[int], title: str, context: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    section_numbers = [n for chap in chapters for n in natural_section_order(chap)]
    sections = load_sections_by_numbers(section_numbers)

    lines: list[str] = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append(context)
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Del 1: Lovtekst (TEK17)")
    lines.append("")

    for num in section_numbers:
        sec = sections.get(num)
        if not sec:
            continue
        lines.append(f"### § {num}: {sec['title']}")
        lines.append("")
        lines.append(sec.get("full_text", ""))
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Del 2: DiBK-veiledning")
    lines.append("")

    for chap in chapters:
        files = collect_veiledning(chap)
        for vf in files:
            rel = vf.relative_to(VEILEDNING)
            lines.append(f"### `{rel}`")
            lines.append("")
            lines.append(vf.read_text())
            lines.append("")

    output = OUTPUT_DIR / f"{name}.md"
    output.write_text("\n".join(lines))
    size_kb = output.stat().st_size / 1024
    print(f"Wrote {output.relative_to(REPO)} ({size_kb:.1f} KB)")


def main() -> None:
    write_package(
        name="chat-e-kap11-brann",
        chapters=[11],
        title="TEK17 QA-pakke: Kap 11 (Brann)",
        context=(
            "Alt du trenger for Fase 3a — Kap 11 brann QA.\n\n"
            "Inneholder: Full lovtekst §§ 11-1 til 11-17, samt all "
            "DiBK-veiledning (inkludert undermapper som tek17-11-8/ med "
            "21 filer om brannceller og preaksepterte ytelser)."
        ),
    )
    write_package(
        name="chat-f-kap14-energi",
        chapters=[14],
        title="TEK17 QA-pakke: Kap 14 (Energi)",
        context=(
            "Alt du trenger for Fase 3b — Kap 14 energi QA.\n\n"
            "Inneholder: Full lovtekst §§ 14-1 til 14-5, samt all "
            "DiBK-veiledning med energirammetabellen (13 bygningskategorier) "
            "og minimumskravtabellene (U-verdier, lekkasjetall)."
        ),
    )
    write_package(
        name="chat-g-kap12-13-uu-inneklima",
        chapters=[12, 13],
        title="TEK17 QA-pakke: Kap 12 (Planløsning) + Kap 13 (Inneklima)",
        context=(
            "Alt du trenger for Fase 3c — Kap 12 + Kap 13 QA.\n\n"
            "Inneholder: Full lovtekst §§ 12-1 til 12-18 og §§ 13-1 til 13-16, "
            "samt all DiBK-veiledning (UU-krav, tilgjengelig boenhet, "
            "ventilasjonskrav per romtype)."
        ),
    )


if __name__ == "__main__":
    main()
