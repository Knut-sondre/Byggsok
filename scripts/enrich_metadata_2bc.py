#!/usr/bin/env python3
"""Enrich metadata for Fase 2B (rettspraksis) and 2C (forarbeider + rundskriv).

Changes:
- Split `related` → `law_sections` + `related`
- Add `concepts` from conclusions/body text
- Fix year-only dates to YYYY-01-01 (rettspraksis)
- Add llm_enriched flag
"""

import re
import sys
from pathlib import Path

import yaml


# ── Helpers ──────────────────────────────────────────────────────────

def read_file(path: Path) -> tuple[dict, str]:
    """Read markdown file, return (frontmatter_dict, body_text)."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?\n)---\n(.*)", text, re.DOTALL)
    if not m:
        raise ValueError(f"No frontmatter in {path}")
    fm = yaml.safe_load(m.group(1))
    body = m.group(2)
    return fm, body


def write_file(path: Path, fm: dict, body: str, field_order: list[str]):
    """Write markdown file with ordered frontmatter."""
    lines = ["---\n"]
    written = set()
    for key in field_order:
        if key in fm:
            lines.append(format_field(key, fm[key]))
            written.add(key)
    # Any remaining fields
    for key, val in fm.items():
        if key not in written:
            lines.append(format_field(key, val))
    lines.append("---\n")
    lines.append(body)
    path.write_text("".join(lines), encoding="utf-8")


def format_field(key: str, val) -> str:
    """Format a single YAML field preserving style."""
    if val is None:
        return f"{key}:\n"
    if isinstance(val, bool):
        return f"{key}: {'true' if val else 'false'}\n"
    if isinstance(val, (int, float)):
        return f"{key}: {val}\n"
    if isinstance(val, str):
        # Multi-line strings
        if "\n" in val or len(val) > 100:
            # Use > style for summaries and conclusions
            indented = "\n".join(f"  {line}" for line in val.strip().split("\n"))
            return f"{key}: >\n{indented}\n"
        # Quote dates and strings that look like numbers
        if re.match(r"^\d{4}(-\d{2}(-\d{2})?)?$", val):
            return f"{key}: '{val}'\n"
        # Quote strings with special YAML chars
        if any(c in val for c in ":{}[]&*?|>!%@`#,"):
            # Use single quotes, escape existing single quotes
            escaped = val.replace("'", "''")
            return f"{key}: '{escaped}'\n"
        return f"{key}: {val}\n"
    if isinstance(val, list):
        if not val:
            return f"{key}: []\n"
        # Check if list items are strings or complex
        if all(isinstance(v, str) for v in val):
            lines = [f"{key}:\n"]
            for item in val:
                if "\n" in item or len(item) > 80:
                    # Multi-line list item
                    first, *rest = item.strip().split("\n")
                    lines.append(f"- >\n  {first}\n")
                    for r in rest:
                        lines.append(f"  {r}\n")
                else:
                    lines.append(f"- {item}\n")
            return "".join(lines)
        # Fallback for complex items
        return yaml.dump({key: val}, default_flow_style=False, allow_unicode=True)
    return yaml.dump({key: val}, default_flow_style=False, allow_unicode=True)


def is_section_ref(ref: str) -> bool:
    """Check if a reference is a § reference (not a document reference)."""
    return bool(re.match(r"^(pbl|sak10|tek17)-\d", ref))


def extract_concepts(fm: dict, body: str) -> list[str]:
    """Extract legal concepts from conclusions, title, summary and body."""
    text_parts = []
    if fm.get("title"):
        text_parts.append(fm["title"])
    if fm.get("summary"):
        text_parts.append(fm["summary"])
    for c in fm.get("conclusions", []):
        if isinstance(c, str):
            text_parts.append(c)
    text_parts.append(body)
    full_text = " ".join(text_parts).lower()

    concepts = set()

    # Building types and structures
    BUILDING_TERMS = {
        "garasje": "garasje", "uthus": "uthus", "tilbygg": "tilbygg",
        "påbygg": "påbygg", "terrasse": "terrasse", "balkong": "balkong",
        "veranda": "veranda", "carport": "carport", "anneks": "anneks",
        "sjøbod": "sjøbod", "naust": "naust", "brygge": "brygge",
        "levegg": "levegg", "støttemur": "støttemur", "platting": "platting",
        "drivhus": "drivhus", "svømmebasseng": "svømmebasseng",
        "bolig": "bolig", "boenhet": "boenhet", "hytte": "hytte",
        "fritidsbolig": "fritidsbolig", "leilighet": "leilighet",
        "vindkraftverk": "vindkraftverk", "parkeringsplass": "parkering",
        "parkeringsanlegg": "parkering", "gangvei": "gangvei",
        "lekeplass": "lekeplass", "campingplass": "campingplass",
        "småhus": "småhus", "enebolig": "enebolig", "rekkehus": "rekkehus",
        "blokk": "blokk", "tomannsbolig": "tomannsbolig",
        "driftsbygning": "driftsbygning", "landbruk": "landbruk",
        "mur": "mur", "gjerde": "gjerde", "skilting": "skilt",
        "reklame": "reklame", "antenne": "antenne",
        "skolebygning": "skolebygning", "barnehage": "barnehage",
    }

    # Legal concepts
    LEGAL_TERMS = {
        "nabosamtykke": "nabosamtykke", "nabovarsel": "nabovarsel",
        "klagerett": "klagerett", "klage": "klage",
        "dispensasjon": "dispensasjon", "byggetillatelse": "byggetillatelse",
        "rammetillatelse": "rammetillatelse", "ferdigattest": "ferdigattest",
        "brukstillatelse": "midlertidig brukstillatelse",
        "bruksendring": "bruksendring", "riving": "riving",
        "søknadsplikt": "søknadsplikt", "ansvarsrett": "ansvarsrett",
        "tiltaksklasse": "tiltaksklasse", "kontrollplan": "kontrollplan",
        "reguleringsplan": "reguleringsplan", "kommuneplan": "kommuneplan",
        "detaljregulering": "detaljregulering", "områderegulering": "områderegulering",
        "avstandskrav": "avstandskrav", "4-metersregel": "4-metersregel",
        "gesimshøyde": "gesimshøyde", "mønehøyde": "mønehøyde",
        "grad av utnytting": "grad av utnytting", "bebygd areal": "bebygd areal",
        "bruksareal": "bruksareal", "tvangsmulkt": "tvangsmulkt",
        "overtredelsesgebyr": "overtredelsesgebyr", "forhåndskonferanse": "forhåndskonferanse",
        "plankrav": "plankrav", "rekkefølgekrav": "rekkefølgekrav",
        "utbyggingsavtale": "utbyggingsavtale", "refusjon": "refusjon",
        "opparbeidelse": "opparbeidelse", "tomtedeling": "tomtedeling",
        "seksjonering": "seksjonering", "eiendomsdeling": "eiendomsdeling",
        "konsekvensutredning": "konsekvensutredning", "tilsyn": "tilsyn",
        "ulovlighetsoppfølging": "ulovlighetsoppfølging",
        "strandson": "strandsone", "byggeforbudet": "byggeforbud i strandsone",
        "100-metersbeltet": "100-metersbeltet",
        "presedensvirkning": "presedensvirkning", "presedenseffekt": "presedensvirkning",
        "proporsjonalitet": "proporsjonalitet",
        "rettsanvendelsesskjønn": "rettsanvendelsesskjønn",
        "fritt skjønn": "fritt skjønn",
        "universell utforming": "universell utforming",
        "arkitektonisk utforming": "arkitektonisk utforming",
        "utnyttingsgrad": "utnyttingsgrad",
        "hensynssone": "hensynssone", "arealformål": "arealformål",
        "bevaringsverdi": "bevaringsverdi", "kulturminne": "kulturminne",
        "bygningsvern": "bygningsvern",
        "innsigelse": "innsigelse", "megling": "megling",
        "ekspropriasjon": "ekspropriasjon",
        "kvalitetssikring": "kvalitetssikring",
        "uavhengig kontroll": "uavhengig kontroll",
        "sentral godkjenning": "sentral godkjenning",
        "foretaksgodkjenning": "foretaksgodkjenning",
        "naturfare": "naturfare", "flom": "flom", "skred": "skred",
        "brannsikkerhet": "brannsikkerhet", "brannkrav": "brannkrav",
        "energikrav": "energikrav",
        "støy": "støy", "støykrav": "støykrav",
        "medvirkning": "medvirkning",
        "byggesak": "byggesak",
        "fordel": "fordel-ulempe-vurdering",
        "fordeler og ulemper": "fordel-ulempe-vurdering",
        "vesentlig tilsidesatt": "vesentlig tilsidesatt",
        "allmenne interesser": "allmenne interesser",
        "kommunalt selvstyre": "kommunalt selvstyre",
        "fradeling": "fradeling",
        "løyve": "tillatelse",
        "landbruksveg": "landbruksvei",
        "campingvogn": "campingvogn",
        "erstatningsansvar": "erstatningsansvar",
        "ugyldig": "ugyldighet",
        "culpa": "culpa",
        "forvaltningsvedtak": "forvaltningsvedtak",
        "vilkårslæren": "vilkårslæren",
        "legalitetsprinsippet": "legalitetsprinsippet",
        "myndighetsmisbruk": "myndighetsmisbruk",
        "kommuneplanens arealdel": "kommuneplanens arealdel",
        "arealbruk": "arealbruk",
        "grunneierbidrag": "grunneierbidrag",
        "fortetting": "fortetting",
        "transformasjon": "transformasjon",
        "nabogrense": "nabogrense",
        "tomtegrense": "tomtegrense",
        "byggehøyde": "byggehøyde",
        "planvedtak": "planvedtak",
        "kommunalt selvstyre": "kommunalt selvstyre",
        "rettsvirkning": "rettsvirkning",
        "rettskraft": "rettskraft",
        "gyldighet": "gyldighet",
        "forholdsmessighet": "forholdsmessighet",
        "inngrep": "inngrep",
        "rådighetsinnskrenkning": "rådighetsinnskrenkning",
        "eiendomsrett": "eiendomsrett",
        "sanksjoner": "sanksjoner",
        "pålegg": "pålegg",
        "vedlikehold": "vedlikehold",
        "ombygging": "ombygging",
        "oppføring": "oppføring",
        "hovedombygging": "hovedombygging",
        "plassering": "plassering",
        "terreng": "terreng",
        "fylkesmann": "statsforvalter",
        "naboprotest": "naboprotest",
        "verneområde": "verneområde",
    }

    for term, concept in {**BUILDING_TERMS, **LEGAL_TERMS}.items():
        if term in full_text:
            concepts.add(concept)

    # Remove concepts that overlap with existing topics
    existing_topics = set(fm.get("topics", []))
    concepts -= existing_topics

    # Sort and limit
    result = sorted(concepts)
    if len(result) > 12:
        result = result[:12]
    return result


# ── Field orders ─────────────────────────────────────────────────────

RETTSPRAKSIS_ORDER = [
    "id", "type", "title", "short_title", "court", "reference", "date",
    "result", "dissent", "summary", "law_sections", "related", "topics",
    "concepts", "source_url", "source_name", "last_verified", "status",
    "conclusions", "llm_enriched", "enrichment_version",
]

FORARBEID_ORDER = [
    "id", "type", "title", "short_title", "summary",
    "document_type", "parliament_session",
    "law_sections", "related", "topics", "concepts",
    "source_url", "source_name", "date", "last_verified", "status",
    "conclusions", "llm_enriched", "enrichment_version",
]

RUNDSKRIV_ORDER = [
    "id", "type", "title", "short_title", "summary",
    "law_sections", "related", "topics", "concepts",
    "source_url", "source_name", "date", "last_verified", "status",
    "conclusions", "llm_enriched", "enrichment_version",
]


# ── Processors ───────────────────────────────────────────────────────

def process_rettspraksis(path: Path, dry_run: bool = False) -> dict:
    """Process a rettspraksis file."""
    fm, body = read_file(path)
    changes = []

    # 1. Move related → law_sections (all are ratio decidendi §§)
    related = fm.get("related", [])
    if related and "law_sections" not in fm:
        fm["law_sections"] = [r for r in related if is_section_ref(r)]
        fm["related"] = [r for r in related if not is_section_ref(r)]
        if not fm["related"]:
            fm["related"] = []
        changes.append(f"law_sections={len(fm['law_sections'])}")

    # 2. Fix year-only dates
    date = fm.get("date", "")
    if isinstance(date, (int, float)):
        date = str(int(date))
    if isinstance(date, str) and re.match(r"^\d{4}$", date):
        fm["date"] = f"{date}-01-01"
        changes.append(f"date={fm['date']}")

    # 3. Add concepts (always set field, even if empty)
    if "concepts" not in fm:
        concepts = extract_concepts(fm, body)
        fm["concepts"] = concepts if concepts else []
        changes.append(f"concepts={len(fm['concepts'])}")

    # 4. Add enrichment flag
    if "llm_enriched" not in fm:
        fm["llm_enriched"] = True
        fm["enrichment_version"] = 2

    if not dry_run and changes:
        write_file(path, fm, body, RETTSPRAKSIS_ORDER)

    return {"path": str(path.name), "changes": changes}


def process_forarbeid(path: Path, dry_run: bool = False) -> dict:
    """Process a forarbeid file."""
    fm, body = read_file(path)
    changes = []

    # 1. Split related → law_sections (§-refs) + related (doc-refs)
    related = fm.get("related", [])
    if related and "law_sections" not in fm:
        fm["law_sections"] = [r for r in related if is_section_ref(r)]
        fm["related"] = [r for r in related if not is_section_ref(r)]
        changes.append(f"law_sections={len(fm['law_sections'])}, related={len(fm['related'])}")

    # 2. Add concepts
    if "concepts" not in fm:
        concepts = extract_concepts(fm, body)
        if concepts:
            fm["concepts"] = concepts
            changes.append(f"concepts={len(concepts)}")

    # 3. Add enrichment flag
    if "llm_enriched" not in fm:
        fm["llm_enriched"] = True
        fm["enrichment_version"] = 2

    if not dry_run and changes:
        write_file(path, fm, body, FORARBEID_ORDER)

    return {"path": str(path.name), "changes": changes}


def process_rundskriv(path: Path, dry_run: bool = False) -> dict:
    """Process a rundskriv file."""
    fm, body = read_file(path)
    changes = []

    # 1. Move related → law_sections (all are §-refs for rundskriv)
    related = fm.get("related", [])
    if related and "law_sections" not in fm:
        fm["law_sections"] = [r for r in related if is_section_ref(r)]
        fm["related"] = [r for r in related if not is_section_ref(r)]
        if not fm["related"]:
            fm["related"] = []
        changes.append(f"law_sections={len(fm['law_sections'])}")

    # 2. Add concepts
    if "concepts" not in fm:
        concepts = extract_concepts(fm, body)
        if concepts:
            fm["concepts"] = concepts
            changes.append(f"concepts={len(concepts)}")

    # 3. Add enrichment flag
    if "llm_enriched" not in fm:
        fm["llm_enriched"] = True
        fm["enrichment_version"] = 2

    if not dry_run and changes:
        write_file(path, fm, body, RUNDSKRIV_ORDER)

    return {"path": str(path.name), "changes": changes}


# ── Main ─────────────────────────────────────────────────────────────

def main():
    dry_run = "--dry-run" in sys.argv
    base = Path("data")

    if dry_run:
        print("=== DRY RUN ===\n")

    # Rettspraksis
    print("── Rettspraksis ──")
    rp_dir = base / "rettspraksis"
    rp_files = sorted(rp_dir.glob("*.md"))
    rp_changed = 0
    for f in rp_files:
        if f.name.startswith("_"):
            continue
        result = process_rettspraksis(f, dry_run)
        if result["changes"]:
            rp_changed += 1
            print(f"  {result['path']}: {', '.join(result['changes'])}")
    print(f"  Total: {rp_changed}/{len(rp_files)} files changed\n")

    # Forarbeider
    print("── Forarbeider ──")
    fa_dir = base / "forarbeider"
    fa_files = sorted(fa_dir.glob("*.md"))
    fa_changed = 0
    for f in fa_files:
        if f.name.startswith("_"):
            continue
        result = process_forarbeid(f, dry_run)
        if result["changes"]:
            fa_changed += 1
            print(f"  {result['path']}: {', '.join(result['changes'])}")
    print(f"  Total: {fa_changed}/{len(fa_files)} files changed\n")

    # Rundskriv
    print("── Rundskriv ──")
    rs_dir = base / "rundskriv"
    rs_files = sorted(rs_dir.glob("*.md"))
    rs_changed = 0
    for f in rs_files:
        if f.name.startswith("_"):
            continue
        result = process_rundskriv(f, dry_run)
        if result["changes"]:
            rs_changed += 1
            print(f"  {result['path']}: {', '.join(result['changes'])}")
    print(f"  Total: {rs_changed}/{len(rs_files)} files changed\n")

    mode = "DRY RUN" if dry_run else "APPLIED"
    print(f"=== {mode}: {rp_changed + fa_changed + rs_changed} files total ===")


if __name__ == "__main__":
    main()
