#!/usr/bin/env python3
"""
Process 302 KDD interpretation statements using Claude Batches API.
Generates structured summaries and metadata for each statement.
"""

import os
import json
import time
import re
from pathlib import Path
from typing import Optional
import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

# Configuration
TOLKNINGSUTTALELSER_DIR = Path("/home/user/Byggsok/tolkningsuttalelser/pbl")
OUTPUT_DIR = Path("/home/user/Byggsok/data/tolkningsuttalelser/kdd")
BATCH_FILE = Path("/home/user/Byggsok/.batch_status.json")

# PBL paragraph patterns for extraction
PBL_PATTERN = r'§\s*(\d+)(?:-(\d+))?'
SAK10_PATTERN = r'SAK10\s*§\s*(\d+)(?:-(\d+))?'
TEK_PATTERN = r'TEK\d+\s*§\s*(\d+)(?:-(\d+))?'

def extract_metadata(filename: str, content: str) -> dict:
    """Extract basic metadata from raw KDD statement."""
    # Parse filename like "10_2102-3.md"
    match = re.match(r'(\d+)_(\d+)(?:-(\d+))?\.md', filename)
    if not match:
        return {}

    year_prefix, ref_main, ref_sub = match.groups()
    ref = f"{year_prefix}/{ref_main}" + (f"-{ref_sub}" if ref_sub else "")

    # Extract title (first heading)
    title_match = re.search(r'^#\s+(.+?)$', content, re.MULTILINE)
    title = title_match.group(1) if title_match else f"Uttalelse {ref}"

    # Extract source URL
    url_match = re.search(r'\*\*Kilde:\*\*\s*(\S+)', content)
    url = url_match.group(1) if url_match else None

    # Try to extract year from content or use 2000+year_prefix as fallback
    year_match = re.search(r'(\d{4})', content[:500])
    year = year_match.group(1) if year_match else f"20{year_prefix}"

    return {
        "reference": ref,
        "title": title,
        "url": url,
        "year": year
    }

def extract_pbl_sections(content: str) -> list:
    """Extract PBL section references from content."""
    # Extract from title and content
    sections = set()

    # Look for "§ X-Y" or "§ X" patterns
    for match in re.finditer(PBL_PATTERN, content):
        main = match.group(1)
        sub = match.group(2)
        section = f"pbl-{main}" + (f"-{sub}" if sub else "")
        sections.add(section)

    return sorted(list(sections))

def create_batch_request(filename: str, content: str, idx: int) -> Optional[Request]:
    """Create a single batch request for Claude analysis."""
    metadata = extract_metadata(filename, content)
    if not metadata:
        return None

    # Truncate content if too long (keep first 8000 chars + last 2000 chars)
    if len(content) > 10000:
        content = content[:8000] + "\n\n[... innhold forkortet ...]\n\n" + content[-2000:]

    prompt = f"""Analyser følgende KDD-tolkningsuttalelse og generer strukturert metadata:

TITTEL: {metadata['title']}
REFERANSE: {metadata['reference']}
URL: {metadata.get('url', 'N/A')}

INNHOLD:
{content}

---

Generer svaret i følgende JSON-format:
{{
    "summary": "3-4 setninger som oppsummerer uttalelsen",
    "question_summary": "Hva var hoveddelen spørsmålene/problemstillingen?",
    "conclusion_summary": "Hva er konklusjonene og anbefalingene?",
    "law_sections": ["pbl-XX", "pbl-XX-Y"],  // PBL-paragrafer relevant for denne uttalelsen
    "topics": ["tema1", "tema2"]  // 2-5 temaer: dispensasjon, strandsone, søknadsplikt, bruksendring, eksisterende-byggverk, osv.
}}

REGLER:
- Summaries skal være på norsk
- law_sections skal kun inkludere PBL-paragrafer (format: "pbl-NN" eller "pbl-NN-MM")
- topics skal velges fra: dispensasjon, strandsone, søknadsplikt, bruksendring, eksisterende-byggverk, universell-utforming, energi, tiltak, lovtolking
- Svar med gyldig JSON kun, ingen ekstra tekst
"""

    return Request(
        custom_id=f"kdd-{idx:04d}",
        params=MessageCreateParamsNonStreaming(
            model="claude-opus-4-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
    )

def submit_batch(client: anthropic.Anthropic, requests: list) -> str:
    """Submit batch to Anthropic API."""
    print(f"Submitting batch with {len(requests)} requests...")
    batch = client.messages.batches.create(requests=requests)
    print(f"Batch created: {batch.id}")
    print(f"Status: {batch.processing_status}")
    return batch.id

def wait_for_batch(client: anthropic.Anthropic, batch_id: str, poll_interval: int = 30) -> dict:
    """Poll batch status until complete."""
    print(f"\nWaiting for batch {batch_id} to complete...")
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        print(f"Status: {batch.processing_status} | "
              f"Processed: {batch.request_counts.processing} | "
              f"Succeeded: {batch.request_counts.succeeded} | "
              f"Errored: {batch.request_counts.errored}")

        if batch.processing_status == "ended":
            return batch

        time.sleep(poll_interval)

def process_batch_results(client: anthropic.Anthropic, batch_id: str, filename_map: dict):
    """Process results from completed batch and save files."""
    print(f"\nProcessing results from batch {batch_id}...")

    succeeded = 0
    errored = 0

    for result in client.messages.batches.results(batch_id):
        custom_id = result.custom_id
        idx = int(custom_id.split('-')[1])
        filename = filename_map.get(idx)

        if not filename:
            print(f"Warning: No filename mapping for {custom_id}")
            continue

        if result.result.type == "succeeded":
            try:
                # Extract JSON from response
                text = result.result.message.content[0].text
                metadata = json.loads(text)

                # Read original file to get full content and metadata
                original_file = TOLKNINGSUTTALELSER_DIR / filename
                with open(original_file) as f:
                    content = f.read()

                extracted = extract_metadata(filename, content)

                # Build output structure
                doc = {
                    "id": f"kdd-{custom_id.split('-')[1]}",
                    "type": "tolkningsuttalelse",
                    "title": extracted["title"],
                    "short_title": extracted["title"][:60],
                    "summary": metadata.get("summary", ""),
                    "question_summary": metadata.get("question_summary", ""),
                    "conclusion_summary": metadata.get("conclusion_summary", ""),
                    "topics": metadata.get("topics", []),
                    "law_sections": metadata.get("law_sections", []),
                    "source_url": extracted.get("url", ""),
                    "source_name": "KDD",
                    "date": extracted.get("year", "2000-01-01"),
                    "last_verified": time.strftime("%Y-%m-%d"),
                    "status": "gjeldende",
                    "issuer": "KDD",
                    "case_reference": extracted["reference"],
                    "related": [f"pbl-kap{section.split('-')[1]}" for section in metadata.get("law_sections", []) if len(section) > 0]
                }

                # Save file in appropriate topic subdirectory
                primary_topic = doc["topics"][0] if doc["topics"] else "annet"
                output_subdir = OUTPUT_DIR / primary_topic
                output_subdir.mkdir(parents=True, exist_ok=True)

                output_file = output_subdir / filename

                # Write markdown with YAML frontmatter
                with open(output_file, 'w') as f:
                    f.write("---\n")
                    for key, value in doc.items():
                        if key != "related":
                            if isinstance(value, list):
                                f.write(f"{key}:\n")
                                for item in value:
                                    f.write(f"  - {item}\n")
                            else:
                                f.write(f"{key}: {repr(value) if isinstance(value, str) and ':' in value else value}\n")
                        else:
                            f.write(f"{key}:\n")
                            for item in value:
                                f.write(f"  - {item}\n")
                    f.write("---\n\n")
                    f.write(f"# {doc['title']}\n\n")
                    f.write(f"> **Kilde:** {doc['source_url']}\n\n")
                    f.write(f"## Spørsmål\n\n{doc['question_summary']}\n\n")
                    f.write(f"## Konklusjon\n\n{doc['conclusion_summary']}\n")

                print(f"✓ {filename} → {output_file.relative_to(OUTPUT_DIR.parent)}")
                succeeded += 1

            except (json.JSONDecodeError, IndexError, KeyError) as e:
                print(f"✗ {filename}: Parse error - {e}")
                errored += 1
        else:
            print(f"✗ {custom_id}: {result.result.error}")
            errored += 1

    print(f"\nResults: {succeeded} succeeded, {errored} errored")
    return succeeded, errored

def main():
    """Main batch processing workflow."""
    client = anthropic.Anthropic()

    # Get all KDD files
    kdd_files = sorted([f for f in TOLKNINGSUTTALELSER_DIR.glob("*.md")])
    print(f"Found {len(kdd_files)} KDD statement files")

    # Create batch requests
    requests = []
    filename_map = {}

    for idx, filepath in enumerate(kdd_files):
        with open(filepath) as f:
            content = f.read()

        req = create_batch_request(filepath.name, content, idx)
        if req:
            requests.append(req)
            filename_map[idx] = filepath.name

    print(f"Created {len(requests)} batch requests")

    # Submit batch
    batch_id = submit_batch(client, requests)

    # Save batch ID for reference
    with open(BATCH_FILE, 'w') as f:
        json.dump({"batch_id": batch_id, "filename_map": filename_map}, f)

    # Wait for completion
    batch = wait_for_batch(client, batch_id)

    # Process results
    process_batch_results(client, batch_id, filename_map)

    print("\n✓ Batch processing complete!")

if __name__ == "__main__":
    main()
