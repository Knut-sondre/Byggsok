#!/usr/bin/env python3
"""
Convert tolkningsuttalelser from PBL format to structured KDD format.

This script:
1. Extracts THEME_MAP from generate_index.py
2. Reads all PBL files
3. Calls Claude API to generate summaries
4. Saves structured YAML + markdown to data/tolkningsuttalelser/kdd/{tema}/
"""

import os
import re
import sys
import json
import time
import yaml
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import traceback

try:
    import anthropic
except ImportError:
    print("ERROR: anthropic package not installed. Install with: pip install anthropic")
    sys.exit(1)


# Configuration
PBL_DIR = "/home/user/Byggsok/tolkningsuttalelser/pbl"
KDD_OUTPUT_BASE = "/home/user/Byggsok/data/tolkningsuttalelser/kdd"
GENERATE_INDEX_PATH = "/home/user/Byggsok/scripts/generate_index.py"

# Extract THEME_MAP from generate_index.py
def extract_theme_map():
    """Extract THEME_MAP dictionary from generate_index.py"""
    with open(GENERATE_INDEX_PATH, 'r', encoding='utf-8') as f:
        content = f.read()

    # Find THEME_MAP dictionary
    start = content.find('THEME_MAP = {')
    if start == -1:
        raise ValueError("Could not find THEME_MAP in generate_index.py")

    # Find the end of the dictionary (next top-level closing brace)
    bracket_count = 0
    in_dict = False
    end = start

    for i, char in enumerate(content[start:], start=start):
        if char == '{':
            bracket_count += 1
            in_dict = True
        elif char == '}':
            bracket_count -= 1
            if in_dict and bracket_count == 0:
                end = i + 1
                break

    dict_str = content[start:end]

    # Safely evaluate the dictionary
    theme_map = {}
    lines = dict_str.split('\n')
    for line in lines:
        match = re.match(r'\s*"([^"]+)":\s*"([^"]+)"', line)
        if match:
            key, value = match.groups()
            theme_map[key] = value

    return theme_map


class PBLConverter:
    def __init__(self):
        self.theme_map = extract_theme_map()

        # Initialize Anthropic client (uses ANTHROPIC_API_KEY env var)
        api_key = os.environ.get('ANTHROPIC_API_KEY')
        if not api_key:
            print("ERROR: ANTHROPIC_API_KEY environment variable not set!")
            print("\nTo set it, use:")
            print("  export ANTHROPIC_API_KEY='your-api-key-here'")
            print("\nThen run this script again.")
            sys.exit(1)

        self.client = anthropic.Anthropic(api_key=api_key)
        self.stats = defaultdict(int)
        self.errors = []
        self.skipped = []

    def extract_file_metadata(self, filepath):
        """Extract title, source URL, and reference from file header"""
        title = ""
        source_url = ""
        reference = ""

        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        for line in lines[:15]:
            line_stripped = line.strip()
            if line_stripped.startswith("# ") and not title:
                title = line_stripped[2:].strip()
            elif line_stripped.startswith("**Kilde:**"):
                source_url = line_stripped.replace("**Kilde:**", "").strip()
            elif line_stripped.startswith("**Referanse:**"):
                reference = line_stripped.replace("**Referanse:**", "").strip()

        return title, source_url, reference

    def extract_body_text(self, filepath):
        """Extract the full body text after the YAML header"""
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find the separator (---) and extract content after it
        parts = content.split('---')
        if len(parts) >= 3:
            body = parts[2].strip()
        else:
            body = content.strip()

        return body

    def extract_year_from_reference(self, reference):
        """Extract year from reference like '10/2102-3' -> '2010'"""
        match = re.match(r'(\d+)/', reference)
        if match:
            year_short = int(match.group(1))
            # Map 08-25 to 2008-2025
            if year_short < 30:
                return f"20{year_short:02d}"
            else:
                return f"19{year_short:02d}"
        return "2000"

    def generate_summaries_with_claude(self, title, body):
        """Call Claude API to generate summary, question_summary, conclusion_summary"""
        prompt = f"""Du skal generere oppsummeringer for en tolkningsuttalelse fra KDD som allerede er delvis strukturert. Tre felt er tomme og skal fylles inn: summary, question_summary og conclusion_summary.

BRØDTEKST:
{body}

TITTEL: {title}

Generer BARE disse tre feltene som YAML (ikke hele frontmatter):

summary: >
  [1–3 setninger, maks 500 tegn. Oppsummering av hele uttalelsen. Start med «KDD klargjør/presiserer/vurderer/uttaler seg om...»]

question_summary: >
  [Én setning, maks 200 tegn. Formuler som spørsmål eller «Departementet tar stilling til...»]

conclusion_summary: >
  [Én setning, maks 200 tegn. Departementets svar/konklusjon. Vær presis og juridisk korrekt.]

REGLER:
1. Norsk — alt innhold skal være på norsk
2. Juridisk presisjon — ikke endre, forenkle eller overfortolke substansen
3. Tegngrenser — overhold maksgrensene
4. Hvis brødteksten er kort: gjør ditt beste med det som finnes, basert på tittel og den teksten som finnes
5. Output skal være valid YAML

Svar med BARE YAML-feltene, ikke noe annet."""

        try:
            message = self.client.messages.create(
                model="claude-opus-4-6",
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text

            # Parse YAML from response
            try:
                parsed = yaml.safe_load(response_text)
                return parsed
            except yaml.YAMLError as e:
                print(f"  Warning: Failed to parse YAML response: {e}")
                print(f"  Raw response: {response_text[:200]}")
                # Try manual extraction
                return self.extract_yaml_manually(response_text)

        except anthropic.APIError as e:
            print(f"  API Error: {e}")
            raise

    def extract_yaml_manually(self, text):
        """Manually extract YAML fields from text if parsing fails"""
        result = {}

        for field in ['summary', 'question_summary', 'conclusion_summary']:
            pattern = f"{field}:\\s*>?\\s*(.+?)(?=\\n[a-z_]+:|$)"
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                # Clean up continuation characters
                value = re.sub(r'^\s*', '', value, flags=re.MULTILINE)
                result[field] = value
            else:
                result[field] = f"[Could not extract {field}]"

        return result

    def get_short_title(self, title):
        """Create a short title (max ~80 chars)"""
        if len(title) <= 80:
            return title
        # Find a good break point
        shortened = title[:77].rsplit(' ', 1)[0]
        if shortened:
            return shortened + "..."
        return title[:80]

    def create_frontmatter(self, file_key, title, source_url, reference, year, theme, summaries):
        """Create YAML frontmatter for the KDD file"""
        short_title = self.get_short_title(title)

        frontmatter = {
            'id': f"kdd-{year}-{reference.replace('/', '_')}",
            'type': 'tolkningsuttalelse',
            'title': title,
            'short_title': short_title,
            'summary': summaries.get('summary', ''),
            'topics': [theme],
            'source_url': source_url,
            'source_name': 'KDD',
            'date': year,
            'last_verified': '2026-02-23',
            'status': 'gjeldende',
            'issuer': 'KDD',
            'case_reference': reference,
            'question_summary': summaries.get('question_summary', ''),
            'conclusion_summary': summaries.get('conclusion_summary', ''),
            'law_sections': [],
            'related': [],
        }

        return frontmatter

    def convert_file(self, pbl_filename, file_key, theme, max_retries=3):
        """Convert a single PBL file to KDD format"""
        pbl_path = os.path.join(PBL_DIR, pbl_filename)

        try:
            # Extract metadata
            title, source_url, reference = self.extract_file_metadata(pbl_path)
            if not title or not reference:
                self.skipped.append((pbl_filename, "Missing title or reference"))
                return False

            # Extract body text
            body = self.extract_body_text(pbl_path)
            if not body or len(body) < 50:
                self.skipped.append((pbl_filename, "Body text too short or empty"))
                return False

            # Extract year
            year = self.extract_year_from_reference(reference)

            # Generate summaries with Claude
            retry_count = 0
            summaries = None
            while retry_count < max_retries and summaries is None:
                try:
                    summaries = self.generate_summaries_with_claude(title, body)
                    break
                except anthropic.RateLimitError:
                    if retry_count < max_retries - 1:
                        wait_time = (2 ** retry_count) * 2
                        print(f"  Rate limited. Waiting {wait_time}s...")
                        time.sleep(wait_time)
                        retry_count += 1
                    else:
                        raise
                except anthropic.APIError as e:
                    if retry_count < max_retries - 1:
                        wait_time = 2 + (retry_count * 1)
                        print(f"  API error: {e}. Retrying in {wait_time}s...")
                        time.sleep(wait_time)
                        retry_count += 1
                    else:
                        raise

            if not summaries:
                self.skipped.append((pbl_filename, "Failed to generate summaries after retries"))
                return False

            # Create frontmatter
            frontmatter = self.create_frontmatter(
                file_key, title, source_url, reference, year, theme, summaries
            )

            # Create output directory
            output_dir = os.path.join(KDD_OUTPUT_BASE, theme)
            os.makedirs(output_dir, exist_ok=True)

            # Create output filename
            output_filename = f"{year}-{reference.replace('/', '_')}.md"
            output_path = os.path.join(output_dir, output_filename)

            # Write output file
            with open(output_path, 'w', encoding='utf-8') as f:
                # Write YAML frontmatter
                f.write('---\n')
                yaml.dump(frontmatter, f,
                         default_flow_style=False,
                         allow_unicode=True,
                         sort_keys=False,
                         width=120)
                f.write('---\n\n')
                # Write original body
                f.write(body)
                f.write('\n')

            self.stats['converted'] += 1
            self.stats[f'theme_{theme}'] += 1
            return True

        except Exception as e:
            error_msg = f"{pbl_filename}: {str(e)}"
            self.errors.append(error_msg)
            print(f"  ERROR: {error_msg}")
            traceback.print_exc()
            return False

    def run(self, limit=None):
        """Main conversion process"""
        print("=" * 70)
        print("PBL to KDD Converter")
        print("=" * 70)

        # Get list of PBL files
        pbl_files = sorted([f for f in os.listdir(PBL_DIR)
                           if f.endswith('.md') and f != 'README.md'])

        if limit:
            pbl_files = pbl_files[:limit]

        print(f"\nFound {len(pbl_files)} PBL files to process")
        print(f"Theme map has {len(self.theme_map)} entries\n")

        # Process files
        total = len(pbl_files)
        for i, pbl_filename in enumerate(pbl_files, 1):
            file_key = pbl_filename.replace('.md', '')

            if file_key not in self.theme_map:
                self.skipped.append((pbl_filename, "Not in THEME_MAP"))
                print(f"[{i}/{total}] SKIP {pbl_filename} - not in THEME_MAP")
                continue

            theme = self.theme_map[file_key]
            print(f"[{i}/{total}] Converting {pbl_filename} -> {theme}/...")

            if self.convert_file(pbl_filename, file_key, theme):
                print(f"         ✓ Converted successfully")
            else:
                print(f"         ✗ Conversion failed")

            # Add small delay between API calls
            if i < total:
                time.sleep(0.5)

        # Print summary
        print("\n" + "=" * 70)
        print("Conversion Summary")
        print("=" * 70)
        print(f"\nSuccessfully converted: {self.stats['converted']}")
        print(f"Skipped: {len(self.skipped)}")
        print(f"Errors: {len(self.errors)}")

        if self.stats['converted'] > 0:
            print("\nTheme distribution:")
            for key in sorted(self.stats.keys()):
                if key.startswith('theme_'):
                    theme_name = key.replace('theme_', '')
                    count = self.stats[key]
                    print(f"  {theme_name}: {count}")

        if self.skipped:
            print("\nSkipped files:")
            for filename, reason in self.skipped[:10]:
                print(f"  - {filename}: {reason}")
            if len(self.skipped) > 10:
                print(f"  ... and {len(self.skipped) - 10} more")

        if self.errors:
            print("\nErrors:")
            for error in self.errors[:10]:
                print(f"  - {error}")
            if len(self.errors) > 10:
                print(f"  ... and {len(self.errors) - 10} more")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Convert PBL tolkningsuttalelser to KDD format'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=None,
        help='Limit number of files to process (for testing)'
    )

    args = parser.parse_args()

    converter = PBLConverter()
    converter.run(limit=args.limit)


if __name__ == '__main__':
    main()
