#!/usr/bin/env python3
"""
Shared utilities for converting tolkningsuttalelser to structured format.

Reuses patterns from convert_raw_kdd_to_structured.py and convert_sivilombudet.py.
"""

import re
import textwrap
from pathlib import Path
from typing import Optional

import yaml

# ---------------------------------------------------------------------------
# Text-cleaning (from convert_raw_kdd_to_structured.py)
# ---------------------------------------------------------------------------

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
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def extract_paragraphs(text: str) -> list[str]:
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
    """Try to extract the question/problem statement."""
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
    return extract_summary(text, max_len=max_len)


def extract_conclusion_summary(text: str, max_len: int = 250) -> str:
    """Try to extract the conclusion."""
    m = re.search(r'(?:##?\s*(?:Konklusjon|Avsluttende merknader))\s*\n(.+?)(?=\n##|$)',
                  text, re.DOTALL | re.IGNORECASE)
    if m:
        conclusion = m.group(1).strip().replace('\n', ' ')
        return (conclusion[:max_len].rsplit(' ', 1)[0] + '...') if len(conclusion) > max_len else conclusion

    patterns = [
        r'[Dd]epartementet (?:legger til grunn|konkluderer|fastslo|fastslår)\s+(?:at\s+)?(.+?)(?:\.|$)',
        r'[Ss]ammenfattet|[Oo]ppsummert[^:]*:\s*(.+?)(?:\.|$)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.DOTALL)
        if m:
            s = m.group(1).strip().replace('\n', ' ')
            return (s[:max_len].rsplit(' ', 1)[0] + '...') if len(s) > max_len else s

    paras = extract_paragraphs(text)
    for para in reversed(paras):
        if len(para) > 60:
            return (para[:max_len].rsplit(' ', 1)[0] + '...') if len(para) > max_len else para
    return ''


# ---------------------------------------------------------------------------
# Sivilombudet-specific helpers (from convert_sivilombudet.py)
# ---------------------------------------------------------------------------

RE_PBL_REF = re.compile(r"§\s*(\d{1,2}-\d{1,2})")

SECTION_TO_THEME = {
    "1-1": "saksbehandling", "1-4": "saksbehandling", "1-6": "saksbehandling",
    "1-7": "saksbehandling", "1-8": "strandsone", "1-9": "saksbehandling",
    "19-1": "dispensasjon", "19-2": "dispensasjon", "19-3": "dispensasjon",
    "19-4": "dispensasjon",
    "20-1": "soknadsplikt", "20-2": "soknadsplikt", "20-3": "soknadsplikt",
    "20-4": "soknadsplikt", "20-5": "unntak-soknadsplikt",
    "21-1": "saksbehandling", "21-2": "saksbehandling", "21-3": "saksbehandling",
    "21-4": "saksbehandling", "21-5": "saksbehandling", "21-6": "saksbehandling",
    "21-7": "saksbehandling", "21-8": "saksbehandling",
    "21-9": "bortfall-av-tillatelse", "21-10": "ferdigattest",
    "25-1": "tilsyn", "25-2": "tilsyn",
    "26-1": "fradeling",
    "27-1": "infrastruktur-tilknytning", "27-2": "infrastruktur-tilknytning",
    "27-3": "infrastruktur-tilknytning", "27-4": "infrastruktur-tilknytning",
    "28-1": "naturfare",
    "29-1": "estetikk", "29-2": "estetikk", "29-4": "avstand-hovedregel",
    "30-5": "midlertidige-tiltak",
    "31-2": "eksisterende-byggverk", "31-6": "eksisterende-byggverk",
    "32-1": "ulovlighetsoppfoelging", "32-2": "ulovlighetsoppfoelging",
    "32-3": "ulovlighetsoppfoelging", "32-4": "ulovlighetsoppfoelging",
    "32-5": "ulovlighetsoppfoelging", "32-6": "ulovlighetsoppfoelging",
    "32-7": "ulovlighetsoppfoelging", "32-8": "ulovlighetsoppfoelging",
    "32-9": "ulovlighetsoppfoelging", "32-10": "ulovlighetsoppfoelging",
    "33-1": "gebyr", "33-2": "gebyr",
}


def parse_dato(dato_str: str) -> Optional[str]:
    """Convert date like '17.09.2025' to ISO format '2025-09-17'."""
    m = re.match(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", dato_str)
    if m:
        day, month, year = m.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return None


def extract_pbl_sections(pbl_referanser: list[str]) -> list[str]:
    """Extract section numbers from pbl_referanser strings."""
    sections = set()
    for ref in pbl_referanser:
        for m in RE_PBL_REF.finditer(ref):
            sections.add(m.group(1))
    return sorted(sections)


def infer_themes(sections: list[str]) -> list[str]:
    """Infer themes from referenced sections."""
    themes = set()
    for sec in sections:
        theme = SECTION_TO_THEME.get(sec)
        if theme:
            themes.add(theme)
    if not themes and sections:
        themes.add("saksbehandling")
    return sorted(themes)


# ---------------------------------------------------------------------------
# New utility functions
# ---------------------------------------------------------------------------

def generate_short_title(title: str, max_len: int = 80) -> str:
    """Truncate title to max_len chars on a word boundary."""
    if len(title) <= max_len:
        return title
    return title[:max_len].rsplit(' ', 1)[0] + '...'


def extract_sak10_sections(title: str) -> list[str]:
    """Parse '§ 12-2' from SAK10 title → ['sak10-12-2']."""
    matches = re.findall(r'§\s*(\d{1,2}-\d{1,2})', title)
    seen = []
    for m in matches:
        ref = f"sak10-{m}"
        if ref not in seen:
            seen.append(ref)
    return seen


def parse_pbl_refs_to_law_sections(pbl_refs_str: str) -> list[str]:
    """Parse 'plan- og bygningsloven § 19-2, ...' → ['pbl-19-2', ...]."""
    matches = re.findall(r'§\s*(\d{1,2}-\d{1,2})', pbl_refs_str)
    seen = []
    for m in matches:
        ref = f"pbl-{m}"
        if ref not in seen:
            seen.append(ref)
    return seen


def extract_year_from_reference(ref: str) -> Optional[str]:
    """Parse '16/1609-2' → '2016', '23/2153-2' → '2023'.

    Returns 4-digit year string or None.
    """
    if not ref:
        return None
    m = re.match(r'(\d{2})/', ref)
    if m:
        yy = int(m.group(1))
        return f"20{yy:02d}"
    return None


def extract_ombudsmann_conclusion(text: str) -> Optional[str]:
    """Extract text after 'Ved avslutningen av saken uttalte jeg:'.

    Returns the ombudsman's concluding statement, or None if not found.
    """
    markers = [
        'Ved avslutningen av saken uttalte jeg:',
        'Ved avslutningen av saken uttalte ombudsmannen:',
        'Ved avslutningen av saken uttalte ombudet:',
        'Ved avslutning av saken uttalte jeg:',
    ]
    for marker in markers:
        idx = text.find(marker)
        if idx != -1:
            conclusion = text[idx + len(marker):].strip()
            # Remove surrounding quotes if present
            if conclusion.startswith('«') or conclusion.startswith('"'):
                conclusion = conclusion[1:]
            if conclusion.endswith('»') or conclusion.endswith('"'):
                conclusion = conclusion[:-1]
            return conclusion.strip()
    return None


# ---------------------------------------------------------------------------
# Valid topics and concepts from hypergraph (for LLM validation)
# ---------------------------------------------------------------------------

VALID_TOPICS = [
    "ansvarsrett", "avstand-hovedregel", "avstand-spesialtiltak",
    "bortfall-av-tillatelse", "bruksendring", "dispensasjon",
    "eksisterende-byggverk", "estetikk", "ferdigattest", "fradeling",
    "frittliggende-smaabygg", "gebyr", "grad-av-utnytting",
    "infrastruktur-tilknytning", "midlertidige-tiltak",
    "nabosamtykke-plassering", "nabovarsling", "naturfare", "plankrav",
    "rekkefolgekrav", "saksbehandling", "soknadsplikt", "strandsone",
    "tilsyn", "ulovlighetsoppfoelging", "unntak-soknadsplikt",
]

VALID_CONCEPTS = [
    "ansvarsrett", "atkomst", "avlop", "bod", "boenhet",
    "bortfall-tillatelse", "bra", "brannsikkerhet", "bruksendring", "bya",
    "byggegrense", "campingvogn", "dispensasjon", "eksisterende-byggverk",
    "enkeltvedtak", "estetikk", "ferdigattest", "flom", "flytebrygge",
    "forhandskonferanse", "forvaltningsrett", "fradeling", "garasje",
    "gebyr", "gesimshojde", "grensejustering", "hoveddel", "husbaat",
    "hybel", "igangsettingstillatelse", "kommuneplan", "kvikkleire",
    "levegg", "midlertidig-brukstillatelse", "nabosamtykke", "nabovarsling",
    "naturfare", "oppdeling-boenhet", "overgangsbestemmelser",
    "overtredelsesgebyr", "parkering", "plankrav", "privatrettslig",
    "rammetillatelse", "ras", "refusjon", "reguleringsplan",
    "rekkefolgekrav", "romhojde", "samordningsplikt", "seksjonering",
    "selvbygger", "soknadsplikt", "stottemur", "strandsone",
    "tekniske-krav", "terrenginngrep", "tilbakeforing", "tilgjengelighet",
    "tillatelse", "tilleggsdel", "tilsyn", "tiltaksbegrep", "tomtegrense",
    "tvangsmulkt", "universell-utforming", "utbyggingsavtale",
    "uteoppholdsareal", "utnyttingsgrad", "va-anlegg", "vannforsyning",
]


# ---------------------------------------------------------------------------
# YAML frontmatter writer
# ---------------------------------------------------------------------------

def _wrap_yaml_text(text: str, width: int = 72) -> list[str]:
    """Simple word-wrap for YAML block scalars."""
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


def write_structured_file(frontmatter: dict, body: str, output_path: Path) -> None:
    """Write a structured markdown file with YAML frontmatter.

    Args:
        frontmatter: Dict with all frontmatter fields.
        body: Markdown body content (after frontmatter).
        output_path: Where to write the file.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = ['---']

    # Simple scalar fields
    for key in ['id', 'type']:
        if key in frontmatter:
            lines.append(f'{key}: {frontmatter[key]}')

    # Quoted scalar fields (may contain special chars)
    for key in ['title', 'short_title']:
        if key in frontmatter:
            val = frontmatter[key].replace('"', '\\"')
            lines.append(f'{key}: "{val}"')

    # Block scalar fields
    for key in ['summary', 'question_summary', 'conclusion_summary']:
        if key in frontmatter:
            lines.append(f'{key}: >')
            for chunk in _wrap_yaml_text(frontmatter[key]):
                lines.append(f'  {chunk}')

    # List fields
    for key in ['topics', 'concepts']:
        if key in frontmatter:
            vals = frontmatter[key]
            if vals:
                lines.append(f'{key}:')
                for v in vals:
                    lines.append(f'  - {v}')
            else:
                lines.append(f'{key}: []')

    # URL field (unquoted)
    if 'source_url' in frontmatter:
        lines.append(f'source_url: {frontmatter["source_url"]}')

    # More simple fields
    for key in ['source_name']:
        if key in frontmatter:
            lines.append(f'{key}: {frontmatter[key]}')

    # Quoted date fields
    for key in ['date', 'last_verified']:
        if key in frontmatter:
            lines.append(f'{key}: "{frontmatter[key]}"')

    # Status fields
    for key in ['status', 'issuer']:
        if key in frontmatter:
            lines.append(f'{key}: {frontmatter[key]}')

    # Case reference (quoted)
    if 'case_reference' in frontmatter:
        val = frontmatter['case_reference'].replace('"', '\\"')
        lines.append(f'case_reference: "{val}"')

    # Law sections
    if 'law_sections' in frontmatter:
        secs = frontmatter['law_sections']
        if secs:
            lines.append('law_sections:')
            for s in secs:
                lines.append(f'  - {s}')
        else:
            lines.append('law_sections: []')

    # Related
    if 'related' in frontmatter:
        related = frontmatter['related']
        if related:
            lines.append('related:')
            for r in related:
                lines.append(f'  - {r}')
        else:
            lines.append('related: []')

    # LLM enrichment flag
    if frontmatter.get('llm_enriched'):
        lines.append('llm_enriched: true')

    lines.append('---')
    lines.append('')

    # Body
    lines.append(body.strip())
    lines.append('')

    output_path.write_text('\n'.join(lines), encoding='utf-8')


def sanitize_filename(ref: str) -> str:
    """Convert a reference like '16/1609-2' to a safe filename '16-1609-2'."""
    return ref.replace('/', '-').replace(' ', '-').strip('-')
