#!/usr/bin/env python3
"""Deterministisk fiksing av KDD-filer FØR manuell LLM-gjennomgang.

Fikser kun ting som kan løses 100% korrekt uten LLM:

1. Slett ID-duplikater (underscore-variant) — behold dash-variant (beriket)
2. Normaliser feltnavn: url → source_url, reference → case_reference
3. Legg til manglende standardfelt: source_name, status, last_verified
4. Fiks dato 2098 → 1998
5. Standardiser year-only datoer: '2010' → '2010-01-01'
6. Ekstraher case_reference fra body-tekst hvis tomt
7. Utled korrekt år fra case_reference der dato er feil

Kjøring:
    python scripts/fix_kdd_deterministic.py           # Tørrkjøring
    python scripts/fix_kdd_deterministic.py --execute  # Utfør endringer
"""

import os
import re
import sys
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import date

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
KDD_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "kdd"
TODAY = date.today().isoformat()


# ---------------------------------------------------------------------------
# YAML frontmatter parsing (preserverer body)
# ---------------------------------------------------------------------------

def parse_file(path: Path) -> tuple[dict | None, str, str]:
    """Parse frontmatter and body. Returns (meta, frontmatter_raw, body)."""
    content = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)", content, re.DOTALL)
    if not m:
        return None, "", content
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None, m.group(1), m.group(2)
    return meta, m.group(1), m.group(2)


def write_frontmatter(meta: dict, body: str) -> str:
    """Serialize meta + body back to markdown with YAML frontmatter."""
    # Definert feltrekkefølge for konsistent output
    field_order = [
        "id", "type", "title", "short_title",
        "summary", "question_summary", "conclusion_summary", "conclusions",
        "topics", "law_sections", "related",
        "source_url", "source_name",
        "date", "last_verified", "status", "issuer", "case_reference",
    ]

    ordered = {}
    for key in field_order:
        if key in meta:
            ordered[key] = meta[key]
    # Legg til eventuelle uventede felt på slutten
    for key in meta:
        if key not in ordered:
            ordered[key] = meta[key]

    yaml_str = yaml.dump(
        ordered,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
        width=120,
    )
    # Sørg for at body starter med newline etter ---
    if body and not body.startswith("\n"):
        body = "\n" + body
    return f"---\n{yaml_str}---{body}"


# ---------------------------------------------------------------------------
# Duplikat-identifisering
# ---------------------------------------------------------------------------

def find_duplicate_pairs() -> list[tuple[Path, Path]]:
    """Finn filpar som bare skiller seg med dash vs underscore.

    Returnerer (keep, delete) tupler der keep=dash-variant, delete=underscore.
    """
    files = sorted(KDD_DIR.glob("*.md"))
    name_map = {}
    for f in files:
        if f.name == "INDEX.md":
            continue
        name_map[f.name] = f

    pairs = []
    seen = set()

    for name, path in sorted(name_map.items()):
        if name in seen:
            continue

        # Sjekk om det finnes en variant med underscore byttet til dash
        # eller omvendt. Mønsteret er: YYYY-YY_NNNN.md vs YYYY-YY-NNNN.md
        # Underscore-varianten er den eldre/uberikede.
        if "_" in name:
            # Denne er underscore-variant. Finn dash-variant.
            # Prøv å bytte første underscore etter årstall-prefix til dash
            dash_name = try_dash_variant(name)
            if dash_name and dash_name in name_map and dash_name != name:
                keep = name_map[dash_name]
                delete = path
                pairs.append((keep, delete))
                seen.add(name)
                seen.add(dash_name)

    return pairs


def try_dash_variant(underscore_name: str) -> str | None:
    """Konverter underscore-filnavn til dash-variant.

    2024-24_2555.md → 2024-24-2555.md
    2020-201011320eotkh_guh.md → 2020-201011320eotkh-guh.md
    2098-98_6718.md → 2098-98-6718.md
    """
    # Fjern .md
    stem = underscore_name[:-3]
    # Finn og erstatt den siste underscore med dash
    # (noen filer har bare én underscore, noen har flere)
    # Strategi: erstatt underscore ett-for-ett og sjekk
    parts = stem.split("_")
    if len(parts) == 2:
        return parts[0] + "-" + parts[1] + ".md"
    # Mer enn 2 deler — prøv å erstatte bare den første underscore
    return stem.replace("_", "-", 1) + ".md"


# ---------------------------------------------------------------------------
# Fikser
# ---------------------------------------------------------------------------

class FixReport:
    """Samler opp alle endringer for rapportering."""

    def __init__(self):
        self.duplicates_deleted: list[str] = []
        self.duplicates_merged_topics: list[tuple[str, list]] = []
        self.field_renames: list[tuple[str, str, str]] = []  # (file, old, new)
        self.fields_added: list[tuple[str, str, str]] = []  # (file, field, value)
        self.date_fixes: list[tuple[str, str, str]] = []  # (file, old, new)
        self.case_ref_extracted: list[tuple[str, str]] = []  # (file, ref)
        self.year_fixes: list[tuple[str, str, str]] = []  # (file, old_date, new_date)
        self.body_content_dupes: list[tuple[str, str, str]] = []  # (file, body_ref, match_file)
        self.errors: list[str] = []

    def summary(self) -> str:
        lines = [
            "=" * 60,
            "KDD DETERMINISTISK FIKSING — RAPPORT",
            "=" * 60,
            "",
            f"Duplikater slettet:          {len(self.duplicates_deleted)}",
            f"Duplikater med topic-merge:   {len(self.duplicates_merged_topics)}",
            f"Feltnavn normalisert:         {len(self.field_renames)}",
            f"Standardfelt lagt til:        {len(self.fields_added)}",
            f"Datoer fikset (2098→1998):    {len(self.date_fixes)}",
            f"Year-only → ISO-dato:         {len(self.year_fixes)}",
            f"case_reference ekstrahert:    {len(self.case_ref_extracted)}",
            f"Body-innhold duplikater:      {len(self.body_content_dupes)}",
        ]

        if self.duplicates_deleted:
            lines += ["", "--- Duplikater slettet ---"]
            for f in self.duplicates_deleted:
                lines.append(f"  SLETT: {f}")

        if self.duplicates_merged_topics:
            lines += ["", "--- Topics merget fra underscore→dash ---"]
            for f, topics in self.duplicates_merged_topics:
                lines.append(f"  {f}: +{topics}")

        if self.field_renames:
            lines += ["", "--- Feltnavn normalisert ---"]
            for f, old, new in self.field_renames:
                lines.append(f"  {f}: {old} → {new}")

        if self.fields_added:
            lines += ["", "--- Standardfelt lagt til ---"]
            for f, field, val in self.fields_added:
                lines.append(f"  {f}: +{field}={val}")

        if self.date_fixes:
            lines += ["", "--- Datoer fikset ---"]
            for f, old, new in self.date_fixes:
                lines.append(f"  {f}: {old} → {new}")

        if self.year_fixes:
            lines += ["", "--- Year-only → ISO ---"]
            for f, old, new in self.year_fixes:
                lines.append(f"  {f}: {old} → {new}")

        if self.case_ref_extracted:
            lines += ["", "--- case_reference ekstrahert fra body ---"]
            for f, ref in self.case_ref_extracted:
                lines.append(f"  {f}: {ref}")

        if self.body_content_dupes:
            lines += ["", "--- Body-innhold duplikater (MANUELL GJENNOMGANG) ---"]
            lines.append("  Disse filene har body-tekst fra en annen fil (feil scraping).")
            lines.append("  Anbefaling: slett disse og behold den matchede filen.")
            for f, ref, match in self.body_content_dupes:
                lines.append(f"  {f}: body ref={ref} → matcher {match}")

        if self.errors:
            lines += ["", "--- FEIL ---"]
            for e in self.errors:
                lines.append(f"  ⚠ {e}")

        total = (
            len(self.duplicates_deleted)
            + len(self.field_renames)
            + len(self.fields_added)
            + len(self.date_fixes)
            + len(self.year_fixes)
            + len(self.case_ref_extracted)
        )
        lines += ["", f"Totalt {total} endringer."]
        return "\n".join(lines)


def extract_case_ref_from_body(body: str) -> str | None:
    """Ekstraher saksreferanse (f.eks. 24/1648) fra body-tekst.

    Ser etter 'Vår referanse:' etterfulgt av referansenummer.
    """
    # Mønster 1: "Vår referanse:\n\nYY/NNNN"
    m = re.search(r"Vår referanse:\s*\n\s*(\d{2}/\d{3,5}(?:-\d+)?)", body)
    if m:
        return m.group(1)

    # Mønster 2: "Referanse:** YY_NNNN" eller "Referanse:** YY/NNNN"
    m = re.search(r"Referanse:\*?\*?\s*(\d{2}[/_]\d{3,5}(?:-\d+)?)", body)
    if m:
        return m.group(1).replace("_", "/")

    return None


def derive_year_from_case_ref(case_ref: str) -> int | None:
    """Utled fullt årstall fra saksreferanse.

    '24/1648' → 2024, '98/6718' → 1998, '08/2303' → 2008
    """
    m = re.match(r"(\d{2})[/_]", case_ref)
    if not m:
        return None
    yy = int(m.group(1))
    # Anta 2000-tallet for 00-30, 1900-tallet for 90-99
    if yy <= 30:
        return 2000 + yy
    elif yy >= 90:
        return 1900 + yy
    else:
        # 31-89: usikker, men sannsynligvis 19xx for KDD-kontekst
        return 1900 + yy


def extract_date_from_body(body: str) -> str | None:
    """Prøv å ekstrahere eksakt dato fra body-tekst.

    Ser etter 'Dato: DD.MM.YYYY' mønster.
    """
    m = re.search(r"Dato:\s*(\d{2})\.(\d{2})\.(\d{4})", body)
    if m:
        day, month, year = m.group(1), m.group(2), m.group(3)
        return f"{year}-{month}-{day}"
    return None


def fix_single_file(
    path: Path,
    report: FixReport,
    pre_merged_meta: dict | None = None,
    pre_merged_body: str | None = None,
) -> tuple[dict, str] | None:
    """Appliser alle deterministiske fikser på én fil.

    Returnerer (updated_meta, body) eller None hvis ingen endringer.
    Kan motta pre-merged meta/body fra duplikat-merge.
    """
    if pre_merged_meta is not None:
        meta, body = pre_merged_meta, pre_merged_body
        changed = True  # Allerede endret via merge
    else:
        meta, raw_fm, body = parse_file(path)
        if meta is None:
            return None
        changed = False

    fname = path.name

    # --- Fix 1: Normaliser feltnavn ---

    # url → source_url
    if "url" in meta and "source_url" not in meta:
        meta["source_url"] = meta.pop("url")
        report.field_renames.append((fname, "url", "source_url"))
        changed = True
    elif "url" in meta and "source_url" in meta:
        # Begge finnes — fjern url (source_url er autoritativ)
        del meta["url"]
        report.field_renames.append((fname, "url (duplikat)", "fjernet"))
        changed = True

    # reference → case_reference
    if "reference" in meta and "case_reference" not in meta:
        ref_val = str(meta.pop("reference"))
        # Normaliser separator: 24_2555 → 24/2555
        meta["case_reference"] = ref_val.replace("_", "/")
        report.field_renames.append((fname, "reference", "case_reference"))
        changed = True
    elif "reference" in meta and "case_reference" in meta:
        # Begge finnes — fjern reference
        del meta["reference"]
        report.field_renames.append((fname, "reference (duplikat)", "fjernet"))
        changed = True

    # Normaliser case_reference separator: _ → /
    if "case_reference" in meta:
        cr = str(meta["case_reference"])
        if "_" in cr:
            meta["case_reference"] = cr.replace("_", "/")
            report.field_renames.append((fname, f"case_reference '{cr}'", cr.replace("_", "/")))
            changed = True

    # --- Fix 2: Legg til manglende standardfelt ---

    if "source_name" not in meta:
        meta["source_name"] = "KDD"
        report.fields_added.append((fname, "source_name", "KDD"))
        changed = True

    if "status" not in meta:
        meta["status"] = "gjeldende"
        report.fields_added.append((fname, "status", "gjeldende"))
        changed = True

    if "issuer" not in meta:
        meta["issuer"] = "KDD"
        report.fields_added.append((fname, "issuer", "KDD"))
        changed = True

    if "last_verified" not in meta:
        meta["last_verified"] = TODAY
        report.fields_added.append((fname, "last_verified", TODAY))
        changed = True

    if "type" not in meta:
        meta["type"] = "tolkningsuttalelse"
        report.fields_added.append((fname, "type", "tolkningsuttalelse"))
        changed = True

    # --- Fix 3: Fiks dato 2098 → 1998 ---

    date_str = str(meta.get("date", ""))
    if date_str.startswith("2098"):
        new_date = date_str.replace("2098", "1998")
        meta["date"] = new_date
        report.date_fixes.append((fname, date_str, new_date))
        changed = True

    # --- Fix 4: Standardiser year-only datoer ---

    date_str = str(meta.get("date", ""))
    if re.match(r"^\d{4}$", date_str):
        # Prøv å finne eksakt dato fra body
        exact_date = extract_date_from_body(body)
        if exact_date and exact_date.startswith(date_str):
            meta["date"] = exact_date
            report.year_fixes.append((fname, date_str, exact_date))
        else:
            meta["date"] = f"{date_str}-01-01"
            report.year_fixes.append((fname, date_str, f"{date_str}-01-01"))
        changed = True

    # --- Fix 5: Ekstraher case_reference fra body hvis tom/manglende ---
    # VIKTIG: Sjekk at referansens år matcher filens dato.
    # Noen filer (2010--*) har fått body-tekst fra nyere dokumenter
    # pga. feil scraping. Disse skal IKKE få case_reference satt.

    cr = str(meta.get("case_reference", "")).strip()
    if not cr:
        extracted = extract_case_ref_from_body(body)
        if extracted:
            ref_year = derive_year_from_case_ref(extracted)
            file_date = str(meta.get("date", ""))
            file_year = int(file_date[:4]) if file_date[:4].isdigit() else None

            if ref_year and file_year and abs(ref_year - file_year) > 2:
                # Body-ref matcher ikke filens år — sannsynlig content-duplikat
                # Ikke sett case_reference, bare logg som advarsel
                pass  # Flagges i steg 2 (body-content-duplikater)
            else:
                meta["case_reference"] = extracted
                report.case_ref_extracted.append((fname, extracted))
                changed = True

    # --- Fix 6: Korriger dato basert på case_reference ---

    date_str = str(meta.get("date", ""))
    cr = str(meta.get("case_reference", ""))
    if cr and date_str:
        derived_year = derive_year_from_case_ref(cr)
        if derived_year:
            date_year = date_str[:4]
            if date_year.isdigit() and int(date_year) != derived_year:
                # Bare fiks åpenbare feil (2098, feil århundre)
                diff = abs(int(date_year) - derived_year)
                if diff >= 90:  # F.eks. 2098 vs 1998 (diff=100)
                    new_date = str(derived_year) + date_str[4:]
                    meta["date"] = new_date
                    report.year_fixes.append((fname, date_str, new_date))
                    changed = True

    if changed:
        return meta, body
    return None


# ---------------------------------------------------------------------------
# Hovedlogikk
# ---------------------------------------------------------------------------

def run(execute: bool = False):
    report = FixReport()
    all_files = sorted(KDD_DIR.glob("*.md"))

    # --- Steg 1: Samle alle filer med metadata ---
    print("Leser alle KDD-filer...")
    file_data = {}  # path → (meta, body)
    for f in all_files:
        if f.name == "INDEX.md":
            continue
        meta, _, body = parse_file(f)
        if meta and meta.get("type") == "tolkningsuttalelse":
            file_data[f] = (meta, body)

    print(f"  {len(file_data)} tolkningsuttalelser funnet")

    # --- Steg 1a: Grupper duplikater etter URL ---
    # Alle filer med identisk source_url er duplikater.
    # Behold den med flest felt, merge topics fra alle.
    print("Finner duplikater (URL + filnavn-mønster)...")
    url_to_files: dict[str, list[Path]] = defaultdict(list)
    for f, (meta, _) in file_data.items():
        url = meta.get("source_url") or meta.get("url") or ""
        if url:
            url_to_files[url].append(f)

    files_to_delete = set()
    files_to_merge_topics: dict[Path, dict[str, set]] = {}

    for url, file_list in url_to_files.items():
        if len(file_list) < 2:
            continue

        # Score: flest felt → best. Ved likt: foretrekk filer med case_reference.
        def score_file(f: Path) -> tuple[int, int, str]:
            meta = file_data[f][0]
            field_count = len(meta)
            has_cr = 1 if meta.get("case_reference") else 0
            return (-field_count, -has_cr, f.name)

        sorted_files = sorted(file_list, key=score_file)
        keep = sorted_files[0]
        duplicates = sorted_files[1:]

        # Samle topics/law_sections/related fra duplikater med matchende dato.
        # Duplikater med >2 år datoavvik har metadata fra feil dokument
        # (scraping-feil) og skal IKKE merges.
        all_extra = {"topics": set(), "law_sections": set(), "related": set()}
        keep_meta = file_data[keep][0]
        keep_year = str(keep_meta.get("date", ""))[:4]
        for dup in duplicates:
            dup_meta = file_data[dup][0]
            dup_year = str(dup_meta.get("date", ""))[:4]

            # Kun merge fra duplikater med lignende dato (ekte duplikater)
            years_ok = True
            if keep_year.isdigit() and dup_year.isdigit():
                if abs(int(keep_year) - int(dup_year)) > 2:
                    years_ok = False

            if years_ok:
                for key in ("topics", "law_sections", "related"):
                    extra = set(dup_meta.get(key) or []) - set(keep_meta.get(key) or [])
                    all_extra[key] |= extra

            files_to_delete.add(dup)
            # Klassifiser type duplikat for rapporten
            dup_name = dup.name
            if dup_name.replace("_", "-", 1) == keep.name or keep.name.replace("_", "-", 1) == dup_name:
                report.duplicates_deleted.append(dup_name)
            else:
                report.duplicates_deleted.append(dup_name)
                report.body_content_dupes.append(
                    (dup_name, f"URL-duplikat av {keep.name}", keep.name)
                )

        if any(all_extra.values()):
            files_to_merge_topics[keep] = all_extra
            extra_topics = sorted(all_extra["topics"])
            if extra_topics:
                report.duplicates_merged_topics.append(
                    (keep.name, extra_topics)
                )

    # --- Steg 1b: Finn body-content duplikater (case_reference mismatch) ---
    # Noen filer (spesielt 2010--*) har fått body fra nyere docs pga. scraping-feil.
    # Disse har ingen URL-match men body-teksten matcher en annen fil.
    print("Sjekker body-content duplikater...")
    cr_to_file: dict[str, Path] = {}
    for f, (meta, _) in file_data.items():
        if f in files_to_delete:
            continue
        cr = str(meta.get("case_reference", "")).replace("_", "/").strip()
        if cr:
            cr_to_file[cr] = f

    for f, (meta, body) in file_data.items():
        if f in files_to_delete:
            continue
        cr = str(meta.get("case_reference", "")).strip()
        if cr:
            continue  # Har allerede case_reference, ikke en body-dupe
        extracted = extract_case_ref_from_body(body)
        if not extracted:
            continue
        ref_year = derive_year_from_case_ref(extracted)
        file_date = str(meta.get("date", ""))
        file_year = int(file_date[:4]) if file_date[:4].isdigit() else None
        if ref_year and file_year and abs(ref_year - file_year) > 2:
            match_file = cr_to_file.get(extracted)
            match_name = match_file.name if match_file else "UKJENT"
            report.body_content_dupes.append((f.name, extracted, match_name))
            files_to_delete.add(f)
            report.duplicates_deleted.append(f.name)

    print(f"  {len(files_to_delete)} duplikater identifisert")

    # --- Steg 2: Prosesser alle filer (unntatt de som skal slettes) ---
    print("Prosesserer alle KDD-filer...")
    files_modified = {}  # path → new content

    for path in sorted(file_data.keys()):
        if path in files_to_delete:
            continue

        # Merge ekstra topics/law_sections fra duplikater (in-memory)
        merge_data = files_to_merge_topics.get(path)
        merged_meta = None
        merged_body = None
        if merge_data:
            meta, body = file_data[path]
            meta = dict(meta)  # Kopi for å ikke mutere original
            for key in ("topics", "law_sections", "related"):
                existing = set(meta.get(key) or [])
                extra = merge_data.get(key, set())
                if extra:
                    meta[key] = sorted(existing | extra)
            merged_meta = meta
            merged_body = body

        # Appliser deterministiske fikser
        result = fix_single_file(path, report, merged_meta, merged_body)
        if result:
            updated_meta, body = result
            files_modified[path] = write_frontmatter(updated_meta, body)

    # --- Rapport ---
    print(report.summary())

    # --- Utfør ---
    if not execute:
        print("\n" + "=" * 60)
        print("TØRRKJØRING — ingen endringer utført.")
        print(f"  {len(files_to_delete)} filer ville blitt slettet")
        print(f"  {len(files_modified)} filer ville blitt oppdatert")
        print("Kjør med --execute for å utføre.")
        print("=" * 60)
        return

    print("\nUtfører endringer...")

    # Slett duplikater
    for path in sorted(files_to_delete):
        path.unlink()
        print(f"  SLETTET: {path.name}")

    # Skriv oppdaterte filer
    for path, content in sorted(files_modified.items()):
        path.write_text(content, encoding="utf-8")
        print(f"  OPPDATERT: {path.name}")

    # Verifisering
    remaining = list(KDD_DIR.glob("*.md"))
    remaining = [f for f in remaining if f.name != "INDEX.md"]
    print(f"\n  Filer før:  {len(all_files) - 1}")  # -1 for INDEX.md
    print(f"  Slettet:    {len(files_to_delete)}")
    print(f"  Oppdatert:  {len(files_modified)}")
    print(f"  Filer etter: {len(remaining)}")

    # Sjekk for gjenværende duplikater
    ids = defaultdict(list)
    for f in remaining:
        meta, _, _ = parse_file(f)
        if meta:
            ids[meta.get("id", "")].append(f.name)
    dup_ids = {k: v for k, v in ids.items() if len(v) > 1}
    if dup_ids:
        print(f"\n  ⚠ Gjenværende ID-duplikater: {len(dup_ids)}")
        for id_, files in sorted(dup_ids.items()):
            print(f"    {id_}: {files}")
    else:
        print("  ✓ Ingen gjenværende ID-duplikater")

    print("\n✓ Ferdig!")


def main():
    parser = argparse.ArgumentParser(
        description="Deterministisk fiksing av KDD-filer"
    )
    parser.add_argument(
        "--execute", action="store_true",
        help="Utfør endringene (standard: tørrkjøring)"
    )
    args = parser.parse_args()
    run(execute=args.execute)


if __name__ == "__main__":
    main()
