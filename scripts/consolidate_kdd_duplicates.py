#!/usr/bin/env python3
"""Consolidate KDD tolkningsuttalelser: remove cross-theme duplicates.

Problem: Each KDD document is copied into every topic folder it belongs to,
creating 701 files for only 342 unique documents. The `topics` field in YAML
frontmatter already carries the same information, making the folder duplication
redundant.

Strategy:
1. Group all files by `id` from frontmatter.
2. For each unique id:
   - Pick the LONGEST file (most complete version).
   - Merge `topics` from ALL copies into a single union set.
   - Update the kept file's frontmatter with the merged topics.
3. Move kept files to flat `data/tolkningsuttalelser/kdd/` (no subdirs).
4. Archive old structure to `archive/kdd-theme-folders/`.
5. Special handling for `kdd-2010-` placeholder ID: generate unique IDs
   from case_reference or source_url slug.

Safety:
- NEVER deletes files — old structure is moved to archive/.
- Dry-run mode by default (--execute to actually run).
- Full report printed before any changes.
- Verifies file counts before/after.
"""

import os
import re
import sys
import shutil
import hashlib
import argparse
from pathlib import Path
from collections import defaultdict

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
KDD_DIR = BASE_DIR / "data" / "tolkningsuttalelser" / "kdd"
ARCHIVE_DIR = BASE_DIR / "archive" / "kdd-theme-folders"


def parse_frontmatter(path: Path) -> tuple[dict | None, str]:
    """Parse YAML frontmatter and return (metadata, full_content)."""
    content = path.read_text(encoding="utf-8")
    m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not m:
        return None, content
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None, content
    return meta, content


def generate_unique_id_for_placeholder(meta: dict, path: Path) -> str:
    """Generate a unique ID for files with broken 'kdd-2010-' placeholder ID.

    Uses source_url slug, title hash, or case_reference to create uniqueness.
    """
    # Try extracting slug from source_url
    url = meta.get("source_url", "")
    if url:
        # Extract the last path segment before /id.../
        slug_match = re.search(r'/dokumenter/(.+?)/id\d+', url)
        if slug_match:
            slug = slug_match.group(1).strip("/").split("/")[-1]
            # Clean up: take first meaningful part
            slug = slug[:60]
            # Try to extract year from date or content
            date = str(meta.get("date", ""))
            year = date[:4] if date and date[:4].isdigit() else "unknown"
            return f"kdd-{year}-{slug}"

    # Fallback: hash of title
    title = meta.get("title", "")
    title_hash = hashlib.md5(title.encode()).hexdigest()[:8]
    date = str(meta.get("date", ""))
    year = date[:4] if date and date[:4].isdigit() else "unknown"
    return f"kdd-{year}-{title_hash}"


def update_frontmatter(content: str, new_meta_updates: dict) -> str:
    """Update specific fields in YAML frontmatter without reformatting."""
    m = re.match(r'^(---\n)(.*?)(\n---)', content, re.DOTALL)
    if not m:
        return content

    try:
        meta = yaml.safe_load(m.group(2))
    except yaml.YAMLError:
        return content

    meta.update(new_meta_updates)

    new_yaml = yaml.dump(meta, default_flow_style=False, allow_unicode=True,
                         sort_keys=False, width=120)
    return f"---\n{new_yaml}---{content[m.end(3):]}"


def collect_documents() -> dict[str, list[dict]]:
    """Collect all KDD documents grouped by ID."""
    id_map = defaultdict(list)

    for root, dirs, files in os.walk(KDD_DIR):
        for f in sorted(files):
            if not f.endswith(".md") or f == "INDEX.md":
                continue
            path = Path(root) / f
            folder = Path(root).name
            meta, content = parse_frontmatter(path)
            if not meta or meta.get("type") != "tolkningsuttalelse":
                continue

            doc_id = meta.get("id", "")
            if not doc_id:
                continue

            id_map[doc_id].append({
                "path": path,
                "folder": folder,
                "meta": meta,
                "content": content,
                "size": len(content),
                "filename": f,
            })

    return dict(id_map)


def plan_consolidation(id_map: dict) -> dict:
    """Plan the consolidation: which files to keep, merge, rename."""
    plan = {
        "keep": [],       # (source_path, target_filename, updated_content)
        "archive": [],    # paths to archive
        "stats": {
            "total_files": sum(len(v) for v in id_map.values()),
            "unique_ids": len(id_map),
            "duplicated_ids": sum(1 for v in id_map.values() if len(v) > 1),
            "files_to_archive": 0,
            "placeholder_fixes": 0,
        }
    }

    for doc_id, entries in sorted(id_map.items()):
        is_placeholder = doc_id.endswith("-") or len(doc_id) < 12

        if is_placeholder:
            # Each placeholder file is a DIFFERENT document — keep all with new IDs
            for entry in entries:
                new_id = generate_unique_id_for_placeholder(entry["meta"], entry["path"])

                # Avoid collision
                existing_ids = [k["new_id"] for k in plan["keep"]
                                if "new_id" in k]
                suffix = 0
                orig_new_id = new_id
                while new_id in existing_ids:
                    suffix += 1
                    new_id = f"{orig_new_id}-{suffix}"

                # Update content with new ID
                updated_content = update_frontmatter(
                    entry["content"],
                    {"id": new_id, "topics": sorted(set(entry["meta"].get("topics", [])))}
                )

                # Filename from new ID
                target_filename = new_id.replace("kdd-", "") + ".md"

                plan["keep"].append({
                    "source_path": entry["path"],
                    "target_filename": target_filename,
                    "updated_content": updated_content,
                    "original_id": doc_id,
                    "new_id": new_id,
                    "action": "fix_placeholder",
                })
                plan["stats"]["placeholder_fixes"] += 1
        else:
            # Normal case: pick best version, merge topics
            # Sort by content size descending — pick longest
            entries_sorted = sorted(entries, key=lambda e: e["size"], reverse=True)
            best = entries_sorted[0]

            # Merge topics from ALL copies
            all_topics = set()
            all_law_sections = set()
            all_related = set()
            for e in entries:
                for t in (e["meta"].get("topics") or []):
                    all_topics.add(t)
                for ls in (e["meta"].get("law_sections") or []):
                    all_law_sections.add(ls)
                for r in (e["meta"].get("related") or []):
                    all_related.add(r)

            # Update frontmatter with merged topics
            updates = {"topics": sorted(all_topics)}
            if all_law_sections != set(best["meta"].get("law_sections") or []):
                updates["law_sections"] = sorted(all_law_sections)
            if all_related != set(best["meta"].get("related") or []):
                updates["related"] = sorted(all_related)

            updated_content = update_frontmatter(best["content"], updates)

            # Target filename: use existing filename (already based on case ref)
            target_filename = best["filename"]

            plan["keep"].append({
                "source_path": best["path"],
                "target_filename": target_filename,
                "updated_content": updated_content,
                "original_id": doc_id,
                "new_id": doc_id,
                "action": "keep_best" if len(entries) > 1 else "keep_only",
                "copies": len(entries),
                "size_best": best["size"],
                "size_others": [e["size"] for e in entries_sorted[1:]],
            })

            # Mark other copies for archiving
            for e in entries_sorted[1:]:
                plan["archive"].append(e["path"])

    plan["stats"]["files_to_archive"] = len(plan["archive"])
    return plan


def print_report(plan: dict):
    """Print detailed consolidation report."""
    stats = plan["stats"]
    print("=" * 60)
    print("KDD DUPLIKAT-KONSOLIDERING — RAPPORT")
    print("=" * 60)
    print(f"\nFiler funnet:           {stats['total_files']}")
    print(f"Unike IDer:             {stats['unique_ids']}")
    print(f"IDer med duplikater:    {stats['duplicated_ids']}")
    print(f"Placeholder-fikser:     {stats['placeholder_fixes']}")
    print(f"Filer å arkivere:       {stats['files_to_archive']}")
    print(f"Filer etter konsolidering: {len(plan['keep'])}")

    # Check for filename collisions
    target_filenames = [k["target_filename"] for k in plan["keep"]]
    collisions = [f for f in target_filenames
                  if target_filenames.count(f) > 1]
    if collisions:
        print(f"\n⚠ FILNAVN-KOLLISJONER: {len(set(collisions))}")
        for f in sorted(set(collisions)):
            matches = [k for k in plan["keep"] if k["target_filename"] == f]
            print(f"  {f}:")
            for m in matches:
                print(f"    - {m['new_id']} (fra {m['source_path']})")
    else:
        print("\n✓ Ingen filnavn-kollisjoner")

    # Placeholder fixes
    placeholders = [k for k in plan["keep"] if k["action"] == "fix_placeholder"]
    if placeholders:
        print(f"\nPlaceholder-fikser ({len(placeholders)}):")
        for p in placeholders:
            print(f"  {p['original_id']} → {p['new_id']}")
            print(f"    {p['source_path'].relative_to(BASE_DIR)}")

    # Largest size discrepancies among duplicates
    big_diff = [k for k in plan["keep"]
                if k["action"] == "keep_best"
                and k.get("size_others")
                and min(k["size_others"]) / k["size_best"] < 0.8]
    if big_diff:
        print(f"\nStørrelsesavvik >20% ({len(big_diff)} stk):")
        for k in big_diff[:10]:
            pct = min(k["size_others"]) * 100 // k["size_best"]
            print(f"  {k['new_id']}: best={k['size_best']}, "
                  f"minste kopi={min(k['size_others'])} ({pct}%)")


def execute_consolidation(plan: dict, dry_run: bool = True):
    """Execute the consolidation plan."""
    if dry_run:
        print("\n" + "=" * 60)
        print("TØRRKJØRING — ingen endringer gjort")
        print("Kjør med --execute for å utføre konsolideringen.")
        print("=" * 60)
        return

    print("\nUtfører konsolidering...")

    # Step 1: Create archive directory
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"  Opprettet arkiv: {ARCHIVE_DIR.relative_to(BASE_DIR)}")

    # Step 2: Copy entire old structure to archive
    # We archive ALL theme subdirectories but NOT the top-level INDEX.md
    archived_count = 0
    for item in sorted(KDD_DIR.iterdir()):
        if item.is_dir():
            dest = ARCHIVE_DIR / item.name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(item, dest)
            archived_count += sum(1 for _ in dest.rglob("*.md"))
    print(f"  Arkivert {archived_count} filer i {ARCHIVE_DIR.relative_to(BASE_DIR)}/")

    # Step 3: Remove old theme subdirectories (now safely archived)
    for item in sorted(KDD_DIR.iterdir()):
        if item.is_dir():
            shutil.rmtree(item)
    print("  Fjernet temamapper fra kdd/")

    # Step 4: Write consolidated files to flat kdd/
    written = 0
    for entry in plan["keep"]:
        target = KDD_DIR / entry["target_filename"]

        # Handle filename collision (shouldn't happen, but safety)
        if target.exists():
            stem = target.stem
            suffix = 1
            while target.exists():
                target = KDD_DIR / f"{stem}-dup{suffix}.md"
                suffix += 1

        target.write_text(entry["updated_content"], encoding="utf-8")
        written += 1

    print(f"  Skrevet {written} konsoliderte filer")

    # Step 5: Verify
    final_count = sum(1 for f in KDD_DIR.iterdir()
                      if f.is_file() and f.name.endswith(".md")
                      and f.name != "INDEX.md")
    print(f"\n  Verifisering:")
    print(f"    Filer i kdd/:     {final_count}")
    print(f"    Forventet:        {len(plan['keep'])}")
    if final_count == len(plan["keep"]):
        print("    ✓ Antall stemmer!")
    else:
        print("    ⚠ AVVIK! Sjekk manuelt.")

    # Verify no duplicate filenames
    all_files = [f.name for f in KDD_DIR.iterdir()
                 if f.is_file() and f.name.endswith(".md")]
    dup_names = [f for f in all_files if all_files.count(f) > 1]
    if dup_names:
        print(f"    ⚠ Duplikate filnavn: {set(dup_names)}")
    else:
        print("    ✓ Ingen duplikate filnavn")

    # Verify all unique IDs preserved
    final_ids = set()
    for f in KDD_DIR.iterdir():
        if not f.name.endswith(".md") or f.name == "INDEX.md":
            continue
        meta, _ = parse_frontmatter(f)
        if meta:
            final_ids.add(meta.get("id", ""))
    print(f"    Unike IDer etter:  {len(final_ids)}")


def main():
    parser = argparse.ArgumentParser(
        description="Konsolider KDD-duplikater til flat struktur")
    parser.add_argument("--execute", action="store_true",
                        help="Utfør konsolideringen (standard: tørrkjøring)")
    args = parser.parse_args()

    print("Samler inn KDD-filer...")
    id_map = collect_documents()

    print("Planlegger konsolidering...")
    plan = plan_consolidation(id_map)

    print_report(plan)
    execute_consolidation(plan, dry_run=not args.execute)


if __name__ == "__main__":
    main()
