#!/usr/bin/env python3
"""
Convert raw KDD statements from tolkningsuttalelser/pbl to structured markdown.

Matches the format of the 9 original hand-crafted KDD files in
data/tolkningsuttalelser/kdd/, including all YAML fields.

Input:  /tolkningsuttalelser/pbl/*.md (301 raw files)
Output: /data/tolkningsuttalelser/kdd/<kategori>/*.md
"""

import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Text-cleaning helpers
# ---------------------------------------------------------------------------

# Lines/phrases that are pure UI-noise from regjeringen.no
NOISE_PATTERNS = [
    r'Aktiver Javascript i din nettleser for en bedre opplevelse på regjeringen\.no',
    r'Skriv ut$',
    r'^Tolkningsuttalelse\s*\|?\s*$',
    r'^\|\s*$',
    r'^Dato:\s*\d',
    r'^Publisert:',
    r'^Sist oppdatert:',
]
NOISE_RE = re.compile('|'.join(NOISE_PATTERNS), re.MULTILINE)


def clean_text(raw: str) -> str:
    """Remove UI noise and normalise whitespace."""
    text = NOISE_RE.sub('', raw)
    # Collapse runs of 3+ blank lines into two
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def extract_paragraphs(text: str) -> List[str]:
    """Return non-empty paragraphs from text."""
    return [p.strip() for p in text.split('\n\n') if p.strip()]


def extract_summary(text: str, max_len: int = 300) -> str:
    """First meaningful paragraph as summary (skip metadata blocks)."""
    skip = {'Mottaker:', 'Vi viser til', 'Aktiver Javascript',
            'Vår referanse', 'Deres referanse', 'Det vises til',
            '**Kilde:**', '**Referanse:**'}
    for para in extract_paragraphs(text):
        if len(para) > 60 and not any(s in para for s in skip):
            return (para[:max_len].rsplit(' ', 1)[0] + '...') if len(para) > max_len else para
    return ''


def extract_question_summary(text: str, max_len: int = 250) -> str:
    """
    Try to extract the question/problem statement.
    Looks for 'spørsmålet er', 'problemstilling', 'henvendelsen gjelder' etc.
    Falls back to a short slice of the first substantive paragraph.
    """
    patterns = [
        r'[Ss]pørsmålet er\s+(.+?)(?:\.|$)',
        r'[Pp]roblemstilling(?:en)?\s+(?:er\s+)?(.+?)(?:\.|$)',
        r'[Hh]envendelsen gjelder\s+(.+?)(?:\.|$)',
        r'[Ss]aken gjelder\s+(.+?)(?:\.|$)',
        r'[Vv]i viser til .{10,80}(?:spørsmål|henvendelse)\s+(?:om\s+)?(.+?)(?:\.|$)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.DOTALL)
        if m:
            s = m.group(1).strip().replace('\n', ' ')
            return (s[:max_len].rsplit(' ', 1)[0] + '...') if len(s) > max_len else s

    # Fallback: use a short extract of the first real paragraph
    summary = extract_summary(text, max_len=max_len)
    return summary


def extract_conclusion_summary(text: str, max_len: int = 250) -> str:
    """
    Try to extract the conclusion.
    Looks for 'konklusjon', 'departementet legger til grunn', etc.
    """
    # Find content after a conclusion header
    m = re.search(r'(?:##?\s*(?:Konklusjon|Avsluttende merknader))\s*\n(.+?)(?=\n##|$)',
                  text, re.DOTALL | re.IGNORECASE)
    if m:
        conclusion = m.group(1).strip().replace('\n', ' ')
        return (conclusion[:max_len].rsplit(' ', 1)[0] + '...') if len(conclusion) > max_len else conclusion

    # Look for concluding phrases
    patterns = [
        r'[Dd]epartementet (?:legger til grunn|konkluderer|fastslo|fastslår)\s+(?:at\s+)?(.+?)(?:\.|$)',
        r'[Ss]ammenfattet|[Oo]ppsummert[^:]*:\s*(.+?)(?:\.|$)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.DOTALL)
        if m:
            s = m.group(1).strip().replace('\n', ' ')
            return (s[:max_len].rsplit(' ', 1)[0] + '...') if len(s) > max_len else s

    # Fallback: last meaningful paragraph
    paras = extract_paragraphs(text)
    for para in reversed(paras):
        if len(para) > 60:
            return (para[:max_len].rsplit(' ', 1)[0] + '...') if len(para) > max_len else para
    return ''


# ---------------------------------------------------------------------------
# Law-section helpers
# ---------------------------------------------------------------------------

def extract_law_sections_from_text(title: str, text: str) -> List[str]:
    """
    Return a list of 'pbl-XX-Y' identifiers for every § found in title + text.
    Keeps the first 5 unique ones.
    """
    combined = title + '\n' + text[:2000]
    raw = re.findall(r'§\s*([\d]+(?:-[\d]+)?)', combined)
    seen = []
    for r in raw:
        key = f"pbl-{r}"
        if key not in seen:
            seen.append(key)
        if len(seen) >= 5:
            break
    return seen


def topics_from_law_sections(law_sections: List[str], title: str) -> List[str]:
    """
    Build human-readable topic tags from law sections + title keywords.
    """
    section_topic_map = {
        '1-8':  'strandsone',
        '19-2': 'dispensasjon',
        '19-3': 'dispensasjon',
        '20-1': 'søknadsplikt',
        '20-2': 'søknadsplikt',
        '20-3': 'søknadsplikt',
        '20-4': 'søknadsplikt',
        '20-5': 'søknadsplikt',
        '20-6': 'søknadsplikt',
        '21-1': 'forhåndskonferanse',
        '21-2': 'søknad',
        '21-4': 'tillatelse',
        '21-7': 'saksbehandlingsfrist',
        '26-1': 'rivning',
        '30-1': 'klage',
        '31-2': 'eksisterende-byggverk',
        '31-3': 'bruksendring',
        '32-1': 'ulovlighetsfølging',
        '32-3': 'riving-ulovlig',
        '32-5': 'tvangsmulkt',
        '32-6': 'overtredelsesgebyr',
    }
    # Keywords from title
    title_lower = title.lower()
    keyword_map = {
        'dispensasjon': 'dispensasjon',
        'strandsone': 'strandsone',
        '100-meter': '100-metersbeltet',
        'ulovlig': 'ulovlighetsfølging',
        'riving': 'rivning',
        'klage': 'klage',
        'bruksendring': 'bruksendring',
        'byggegrense': 'byggegrense',
        'nabovars': 'nabovarsel',
        'ansvarsr': 'ansvarsrett',
        'tilsyn': 'tilsyn',
        'søknadsplikt': 'søknadsplikt',
    }

    topics = []
    for sec in law_sections:
        num = sec.replace('pbl-', '')
        if num in section_topic_map and section_topic_map[num] not in topics:
            topics.append(section_topic_map[num])

    for keyword, tag in keyword_map.items():
        if keyword in title_lower and tag not in topics:
            topics.append(tag)

    return topics[:6] if topics else ['tolkningsuttalelse']


# ---------------------------------------------------------------------------
# Categorisation
# ---------------------------------------------------------------------------

def categorize(law_sections: List[str], title: str) -> str:
    secs = ' '.join(law_sections)
    title_lower = title.lower()

    if 'pbl-1-8' in secs or 'strandsone' in title_lower or '100-meter' in title_lower:
        return 'strandsone'
    if any(f'pbl-{n}' in secs for n in ['19-2', '19-3', '19']) or 'dispensasjon' in title_lower:
        return 'dispensasjon'
    if any(f'pbl-{n}' in secs for n in ['32-1', '32-3', '32-5', '32-6', '32']) or 'ulovlig' in title_lower:
        return 'ulovlighetsfølging'
    if any(f'pbl-{n}' in secs for n in ['26-1', '26']) or 'riving' in title_lower or 'rivning' in title_lower:
        return 'rivning'
    if any(f'pbl-{n}' in secs for n in ['30-1', '30']) or 'klage' in title_lower:
        return 'klage'
    if any(f'pbl-{n}' in secs for n in ['31-2', '31-3', '31']) or 'eksisterende' in title_lower:
        return 'eksisterende-byggverk'
    if any(f'pbl-{n}' in secs for n in
           ['20-1', '20-2', '20-3', '20-4', '20-5', '20-6', '21-1', '21-2', '21-4', '21-7']):
        return 'byggesak'
    return 'øvrig'


# ---------------------------------------------------------------------------
# Short-title generator
# ---------------------------------------------------------------------------

def make_short_title(title: str, max_len: int = 60) -> str:
    """
    Generate a short title in the style "KDD om <topic>".
    Strips the leading paragraph reference from the raw title.
    """
    # Remove leading law-section prefix, e.g. "§ 31-2 - ", "§§ 32-2 og 32-3 - "
    # Strategy: if there is a " - " in the title, take everything after the last one
    if ' - ' in title or ' – ' in title:
        clean = re.split(r'\s[-–]\s', title)[-1].strip()
    else:
        # Otherwise strip leading § refs until a real word
        clean = re.sub(r'^(?:§+\s*[\d\-]+\s*(?:og\s*§?\s*[\d\-]+)?\s*,?\s*)+', '', title).strip()
    # Remove trailing descriptors in parens
    clean = re.sub(r'\s*\(.*?\)\s*$', '', clean).strip()
    if not clean:
        return f"KDD: {title}"
    # If the remaining text already starts with "Om", don't add another
    clean_lower = f"{clean[0].lower()}{clean[1:]}"
    if clean_lower.startswith('om '):
        short = f"KDD {clean_lower}"
    else:
        short = f"KDD om {clean_lower}"
    if len(short) > max_len:
        short = short[:max_len].rsplit(' ', 1)[0] + '...'
    return short


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def parse_raw_file(file_path: Path) -> Optional[Dict]:
    try:
        content = file_path.read_text(encoding='utf-8')
    except Exception as e:
        print(f"Read error {file_path}: {e}")
        return None

    # Title
    m = re.match(r'#\s+(.+?)(?:\n|$)', content)
    if not m:
        return None
    title = m.group(1).strip()

    # Source URL
    m = re.search(r'\*\*Kilde:\*\*\s+(\S+)', content)
    source_url = m.group(1) if m else ''

    # Case reference
    m = re.search(r'\*\*Referanse:\*\*\s+(\S+)', content)
    reference = m.group(1) if m else file_path.stem

    # Year from reference prefix (e.g. "10/" → 2010)
    m = re.match(r'(\d{2})', reference)
    year = f"20{m.group(1)}" if m else str(datetime.now().year)

    # Main text (after the --- divider in the raw file)
    # Raw files have exactly one "---\n" separator; text follows it.
    # Also strip the header block (title + Kilde/Referanse lines) if no divider found.
    parts = content.split('---\n', 1)
    if len(parts) == 2:
        raw_text = parts[1]
    else:
        # No divider — skip first 4 lines (title, blank, kilde, referanse)
        lines = content.split('\n')
        raw_text = '\n'.join(lines[4:])
    text = clean_text(raw_text)

    law_sections = extract_law_sections_from_text(title, text)

    return {
        'title': title,
        'reference': reference,
        'source_url': source_url,
        'text': text,
        'law_sections': law_sections,
        'year': year,
    }


# ---------------------------------------------------------------------------
# File writer
# ---------------------------------------------------------------------------

def write_structured_file(parsed: Dict, output_path: Path) -> None:
    title = parsed['title']
    reference = parsed['reference']
    source_url = parsed['source_url']
    text = parsed['text']
    law_sections = parsed['law_sections']
    year = parsed['year']

    ref_slug = reference.replace('/', '-').replace('_', '-').lower()
    statement_id = f"kdd-{year}-{ref_slug}"
    short_title = make_short_title(title)
    summary = extract_summary(text)
    question_summary = extract_question_summary(text)
    conclusion_summary = extract_conclusion_summary(text)
    topics = topics_from_law_sections(law_sections, title)
    date_verified = datetime.now().strftime('%Y-%m-%d')

    title_esc = title.replace('"', '\\"')
    short_esc = short_title.replace('"', '\\"')

    lines = ['---']
    lines.append(f'id: {statement_id}')
    lines.append('type: tolkningsuttalelse')
    lines.append(f'title: "{title_esc}"')
    lines.append(f'short_title: "{short_esc}"')
    lines.append('summary: >')
    # Wrap summary at ~72 chars
    for chunk in _wrap(summary, 72):
        lines.append(f'  {chunk}')
    lines.append('topics:')
    for t in topics:
        lines.append(f'  - {t}')
    lines.append(f'source_url: {source_url}')
    lines.append('source_name: KDD')
    lines.append(f'date: "{year}-01-01"')
    lines.append(f'last_verified: "{date_verified}"')
    lines.append('status: gjeldende')
    lines.append('issuer: KDD')
    lines.append(f'case_reference: "{reference}"')
    lines.append('question_summary: >')
    for chunk in _wrap(question_summary, 72):
        lines.append(f'  {chunk}')
    lines.append('conclusion_summary: >')
    for chunk in _wrap(conclusion_summary, 72):
        lines.append(f'  {chunk}')
    lines.append('law_sections:')
    for sec in law_sections:
        lines.append(f'  - {sec}')
    if not law_sections:
        lines.append('  []')
    lines.append('related: []')
    lines.append('---')
    lines.append('')
    lines.append(f'# {title}')
    lines.append('')
    lines.append('> **Merk**: Denne filen er en strukturert gjengivelse basert på offentlig')
    lines.append(f'> tilgjengelig tolkningsuttalelse fra KDD. Fullstendig tekst finnes på')
    lines.append(f'> [regjeringen.no]({source_url}).')
    lines.append('')

    # Try to split text into sections
    sections = _split_into_sections(text)
    if sections['question']:
        lines.append('## Spørsmål')
        lines.append('')
        lines.append(sections['question'])
        lines.append('')
    if sections['background']:
        lines.append('## Bakgrunn')
        lines.append('')
        lines.append(sections['background'])
        lines.append('')
    lines.append('## Vurdering')
    lines.append('')
    lines.append(sections['assessment'])
    lines.append('')
    if sections['conclusion']:
        lines.append('## Konklusjon')
        lines.append('')
        lines.append(sections['conclusion'])
        lines.append('')

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text('\n'.join(lines), encoding='utf-8')


def _wrap(text: str, width: int) -> List[str]:
    """Very simple word-wrap that keeps existing newlines."""
    if not text:
        return ['']
    words = text.split()
    lines = []
    current = ''
    for word in words:
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = (current + ' ' + word).strip()
    if current:
        lines.append(current)
    return lines or ['']


def _split_into_sections(text: str) -> Dict[str, str]:
    """
    Attempt to split the raw text into logical sections.
    Returns dict with keys: question, background, assessment, conclusion.
    """
    result = {'question': '', 'background': '', 'assessment': '', 'conclusion': ''}

    # Try to detect existing markdown headers
    header_re = re.compile(r'^#+\s+(.+)$', re.MULTILINE)
    headers = [(m.start(), m.group(0), m.group(1).strip()) for m in header_re.finditer(text)]

    if len(headers) >= 2:
        # Use existing headers — find assessment and conclusion blocks
        for i, (pos, hdr, name) in enumerate(headers):
            name_l = name.lower()
            next_pos = headers[i + 1][0] if i + 1 < len(headers) else len(text)
            block = text[pos + len(hdr):next_pos].strip()

            if any(k in name_l for k in ['bakgrunn', 'problemstilling', 'spørsmål', 'innledning']):
                result['background'] = block
            elif any(k in name_l for k in ['konklusjon', 'avsluttende', 'oppsummering']):
                result['conclusion'] = block
            elif any(k in name_l for k in ['vurdering', 'merknader', 'departementets']):
                result['assessment'] += ('\n\n' if result['assessment'] else '') + hdr + '\n\n' + block
            else:
                result['assessment'] += ('\n\n' if result['assessment'] else '') + hdr + '\n\n' + block

        if not result['assessment']:
            result['assessment'] = text
        return result

    # Fallback: use paragraphs
    paras = extract_paragraphs(text)
    if len(paras) == 0:
        result['assessment'] = text
        return result

    skip_prefixes = ('Mottaker:', 'Vår referanse', 'Deres referanse', 'Tolkningsuttalelse')
    clean_paras = [p for p in paras if not any(p.startswith(s) for s in skip_prefixes)]

    if not clean_paras:
        result['assessment'] = text
        return result

    # Question = first paragraph if it ends with ?  or contains spørsmål/problemstilling
    if clean_paras and (clean_paras[0].endswith('?') or
                        any(k in clean_paras[0].lower() for k in ['spørsmål', 'problemstilling', 'henvendelsen gjelder'])):
        result['question'] = clean_paras[0]
        body_paras = clean_paras[1:]
    else:
        body_paras = clean_paras

    # Last paragraph as conclusion if it starts with concluding phrases
    conclude_starts = ('departementet legger til grunn', 'på bakgrunn av', 'sammenfattet',
                       'oppsummert', 'konkluderer', 'departementet konkluderer')
    if body_paras and any(body_paras[-1].lower().startswith(s) for s in conclude_starts):
        result['conclusion'] = body_paras[-1]
        body_paras = body_paras[:-1]

    result['assessment'] = '\n\n'.join(body_paras) if body_paras else text
    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    repo_root = Path('/home/user/Byggsok')
    input_dir = repo_root / 'tolkningsuttalelser' / 'pbl'
    output_base = repo_root / 'data' / 'tolkningsuttalelser' / 'kdd'

    input_files = sorted(input_dir.glob('*.md'))
    total = len(input_files)
    print(f"Found {total} raw KDD files\n")

    stats: Dict[str, int] = {}
    processed = errors = skipped = 0

    for i, fp in enumerate(input_files, 1):
        try:
            parsed = parse_raw_file(fp)
            if not parsed:
                skipped += 1
                continue

            category = categorize(parsed['law_sections'], parsed['title'])
            stats[category] = stats.get(category, 0) + 1

            year = parsed['year']
            ref = parsed['reference'].replace('/', '-').replace('_', '-').lower()
            output_path = output_base / category / f"{year}-{ref}.md"

            write_structured_file(parsed, output_path)
            processed += 1

            if i % 50 == 0:
                print(f"  {i}/{total}...")

        except Exception as e:
            print(f"Error: {fp.name}: {e}")
            errors += 1

    print(f"\nDone: {processed} processed, {skipped} skipped, {errors} errors")
    print("\nBy category:")
    for cat in sorted(stats):
        print(f"  {cat}: {stats[cat]}")


if __name__ == '__main__':
    main()
