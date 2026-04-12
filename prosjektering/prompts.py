"""
Prompt-mal for Lag 3 (AI-kravresolusjon).

Dette er det siste infrastruktur-byggeblokket for Lag 3 i TEK17-
prosjekteringspipelinen. Modulen har to ansvarsområder:

1. **Promptbygging** (`build_chapter_prompt`) — deterministisk,
   importerer ingen API-klient. Tar `ProjectProfile`, kapittelnummer,
   og en ferdiglastet ``context``-dictionary fra ``context_loader`` og
   returnerer en messages-liste som er klar til å sendes til Anthropic
   Messages API.

2. **Runtime-wrapper** (`call_lag3`) — sjekker cache først, kaller
   Anthropic API kun ved cache-miss, parser JSON-respons med
   ``parser.parse_llm_response``, og lagrer resultatet i cache før
   retur. **Import av anthropic-SDK skjer lazy** — kun når en faktisk
   API-kall trengs. Dette er kritisk for offline-modus
   (`engine.evaluate()` uten `--with-requirements`): ingen ledd i
   call-grafen får lov til å importere ``anthropic`` med mindre en
   faktisk Lag 3-kallsekvens er initiert.

Tokenbudsjett:
    Kapittel-kallet prøver å holde total input under ca. 80k tokens.
    Context_loader priorterer allerede tabeller og «Preaksepterte
    ytelser» først i veiledning-tekst, så en enkel char-basert
    truncation på slutten av veiledning-blokkene er tilstrekkelig.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

import yaml

from prosjektering.cache import RequirementCache
from prosjektering.context_loader import SectionContext
from prosjektering.engine import ProjectProfile
from prosjektering.parser import Requirement, parse_llm_response


# ---------------------------------------------------------------------
# Tuning knobs
# ---------------------------------------------------------------------

# Målbudsjett for kontekst-char i én enkelt LLM-forespørsel. 220k char
# ≈ 55-60k tokens på norsk, som holder total input (inkl. system- og
# wrapper-tekst) godt under 80k tokens. Justeres hvis Sonnet
# returnerer trunkeringer.
DEFAULT_MAX_CONTEXT_CHARS = 220_000

# Minstebudsjett for veiledning per §. Når totalbudsjettet er sprengt
# kutter vi veiledningen per § forholdsmessig — men aldri under dette.
MIN_VEILEDNING_CHARS_PER_SECTION = 4_000

# Maks output tokens. Kapittel-svar på ~50-150 Requirement-objekter
# rundt 200 tegn hver gir ~8-12k tokens output. 16k gir litt buffer.
DEFAULT_MAX_OUTPUT_TOKENS = 16_000

DEFAULT_MODEL = "claude-sonnet-4-6"

# Parametre som faktisk påvirker Lag 3-outputten for cache-nøkkelen.
# Supersett av cache.DEFAULT_RELEVANT_PARAMS — alle felt her er
# identiske eller fleksible additions per kapittel.
_CACHE_RELEVANT_PARAMS: tuple[str, ...] = (
    "tiltakstype",
    "brukskategori",
    "brannklasse",
    "risikoklasse",
    "konsekvensklasse",
    "etasjer",
    "boenheter",
    "bra",
    "er_boligblokk",
    "krav_om_heis",
    "er_fritidsbolig",
    "er_frittstaende",
    "offentlig_tilgjengelig",
    "har_boenhet",
    "energikategori",
    "prosjekt_kontekst",
    "har_sprinkler",
    "har_sentralvarme",
    "har_skorstein",
)


# ---------------------------------------------------------------------
# krav_type taxonomy
# ---------------------------------------------------------------------

_TAKSONOMI_PATH = Path(__file__).resolve().parent / "krav_type_taksonomi.yaml"

_taksonomi_cache: dict[str, Any] | None = None


def _load_taksonomi() -> dict[str, Any]:
    """Load and cache the krav_type taxonomy YAML."""
    global _taksonomi_cache
    if _taksonomi_cache is None:
        with open(_TAKSONOMI_PATH) as f:
            _taksonomi_cache = yaml.safe_load(f)
    return _taksonomi_cache


def get_canonical_krav_types(chapter: int) -> list[str]:
    """Return the list of canonical krav_type names for a chapter."""
    taksonomi = _load_taksonomi()
    key = f"kapittel_{chapter}"
    if key not in taksonomi:
        return []
    return taksonomi[key].get("kanoniske_navn", [])


def get_alias_map(chapter: int) -> dict[str, str]:
    """Return alias → canonical mapping for a chapter."""
    taksonomi = _load_taksonomi()
    key = f"kapittel_{chapter}"
    if key not in taksonomi:
        return {}
    return taksonomi[key].get("aliaser", {})


def _build_krav_type_prompt_section(chapter: int) -> str:
    """Build the krav_type instruction block for the system prompt."""
    names = get_canonical_krav_types(chapter)
    if not names:
        return ""
    names_str = ", ".join(names)
    return (
        f"\n\n7. **Bruk ALLTID disse kanoniske krav_type-navn for kapittel "
        f"{chapter}:**\n"
        f"   {names_str}\n"
        f"   Ikke oppfinn nye krav_type-navn. Hvis et krav ikke passer noen "
        f"av navnene over, bruk det nærmeste alternativet og legg en "
        f"forklaring i `\"note\"`."
    )


# ---------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------

_SYSTEM_PROMPT = """\
Du er en senior norsk bygningsingeniør og TEK17-ekspert som jobber
som kravresolver for et automatisert prosjekteringsverktøy. Din
oppgave er å lese lovtekst (TEK17) og DiBK-veiledning for ett
kapittel, sammen med en konkret prosjektprofil, og returnere de
*preaksepterte kravverdiene* som gjelder for dette prosjektet.

Retningslinjer:

1. **Les forskriftsteksten som hovedkilde.** Bruk DiBK-veiledningen
   for å tolke tall og tabeller — spesielt seksjonene merket
   «Preaksepterte ytelser».
2. **Ikke gjett tall.** Hvis veiledningen ikke spesifiserer en
   tallverdi for det aktuelle prosjektet, skriv `"verdi"` som en
   beskrivende streng (f.eks. `"avhenger av romtype"`,
   `"funksjonskrav — ingen tallverdi"`) og legg en forklaring i
   `"note"`.
3. **Velg riktig rad i tabeller.** Tabellene er typisk indeksert på
   brannklasse (BKL), risikoklasse (RK), bygningskategori eller
   rom-type. Les prosjektparametrene nøye og plukk ut KUN de radene
   som er relevante for dette prosjektet. Returner separate
   Requirement-objekter for hver krav_type × relevant dimensjon.
4. **Nummerverdier som strenger.** Alle tall returneres som JSON-
   streng (`"0.18"`, `"EI 60"`, `"115"`). Beholder enhet separat.
5. **Kildene må peke tilbake til forskriftsteksten** (f.eks.
   `"TEK17 §14-2(1) tabell a"`) eller veiledningsfilen hvis verdien
   er hentet derfra (f.eks. `"tek17-11-8/b.md"`).
6. **Strengt JSON.** Svaret MÅ være ren JSON (ingen markdown-fence,
   ingen forklarende prosa før eller etter). Hvis du må skrive en
   kort kommentar, legg den i `"note"`-feltet på ett av
   Requirement-objektene.

Utdatakontrakt (strict JSON — ingen avvik):

```
{
  "requirements": [
    {
      "section_id": "14-2",                    // påkrevd — format "N-N" eller "N-Na"
      "ledd": "1",                             // valgfritt — "1", "2", "1 bokstav a"
      "krav_type": "energiramme",              // påkrevd — kort snake_case
      "verdi": "115",                          // påkrevd — alltid streng
      "enhet": "kWh/(m²·år)",                  // valgfritt
      "kilde": "TEK17 §14-2(1) tabell a",      // valgfritt men sterkt anbefalt
      "note": "kontorbygning"                  // valgfritt
    }
  ]
}
```

Tillatte felter per Requirement: `section_id`, `krav_type`, `verdi`,
`ledd`, `enhet`, `kilde`, `note`. Andre felter vil feile parseren.

Ett Requirement-objekt per distinkt kravverdi. Eksempler:

- Tabell §14-3(1)a har 5 rader (yttervegg, tak, gulv, vindu, lekkasjetall) →
  returner 5 Requirement-objekter.
- §14-2(1) energiramme for smaahus er en formel →
  returner 1 Requirement med `"verdi"` satt til den *beregnede* verdien
  for dette prosjektets BRA (f.eks. `"108.89"` for BRA=180, formel
  `100 + 1600/180`), og legg formelen i `"note"`.
"""


# ---------------------------------------------------------------------
# Prompt building
# ---------------------------------------------------------------------

# Parametre som skal vises i «Prosjektinfo»-blokken, i denne rekkefølgen.
# Dette er de styringsparametrene Lag 3 faktisk bryr seg om — andre
# felter er enten ukjente på dette tidspunktet eller uten betydning
# for kravresolusjonen.
_PROMPT_PARAMS_ORDER: tuple[str, ...] = (
    "tiltakstype",
    "prosjekt_kontekst",
    "brukskategori",
    "bra",
    "etasjer",
    "boenheter",
    "risikoklasse",
    "brannklasse",
    "konsekvensklasse",
    "energikategori",
    "er_boligblokk",
    "har_boenhet",
    "krav_om_heis",
    "har_heis",
    "offentlig_tilgjengelig",
    "er_fritidsbolig",
    "er_frittstaende",
    "har_sprinkler",
    "har_sentralvarme",
    "har_skorstein",
)


def build_chapter_prompt(
    profile: ProjectProfile,
    chapter: int,
    context: dict[str, SectionContext],
    max_context_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
) -> list[dict[str, str]]:
    """Build a messages-list prompt for one TEK17 chapter.

    Returns a list of two message dicts::

        [
            {"role": "system", "content": ...},
            {"role": "user",   "content": ...},
        ]

    Callers that use ``anthropic.Anthropic().messages.create`` should
    split the list: pass the ``system`` message as the ``system=``
    parameter and the remaining messages as ``messages=``. ``call_lag3``
    does this automatically.

    Parameters
    ----------
    profile : ProjectProfile
        The project being evaluated. Must have derived parameters
        already computed (run ``TEK17Engine._derive_parameters`` or
        ``.evaluate()`` first).
    chapter : int
        TEK17 chapter number (1-17).
    context : dict[str, SectionContext]
        Pre-loaded section contexts from
        ``context_loader.ContextLoader.load_sections``. Only sections
        belonging to ``chapter`` are included in the prompt — other
        sections are silently skipped. Sections with empty
        ``lovtekst`` and ``veiledning`` are also skipped.
    max_context_chars : int
        Soft cap on combined lovtekst + veiledning char count. If
        exceeded, veiledning blocks are truncated proportionally so
        that we stay under the Sonnet input budget.
    """
    params = profile.as_dict()
    params_block = _format_params(params)

    chapter_sections = _filter_chapter_sections(context, chapter)
    context_block = _format_context_block(chapter_sections, max_context_chars)

    section_id_list = ", ".join(f"§{sid}" for sid in chapter_sections)

    user_content = f"""\
# Prosjektinfo

{params_block}

# Gjeldende §§ i kapittel {chapter}

{section_id_list if section_id_list else "(ingen § i dette kapittelet gjelder — returner tom liste)"}

# Lovtekst og veiledning

{context_block}

# Oppgave

For hver § listet ovenfor, resolve de konkrete kravverdiene som
gjelder for dette prosjektet. Bruk prosjektparametrene til å velge
riktig rad/celle i tabellene. Returner strengt JSON med følgende
toppnivå-struktur:

```
{{"requirements": [ {{…}}, {{…}}, … ]}}
```

Ingen forklarende prosa utenfor JSON-objektet. Ingen markdown-fence.
Hvert objekt MÅ ha `section_id`, `krav_type` og `verdi`; `ledd`,
`enhet`, `kilde` og `note` er valgfrie men anbefales."""

    system_content = _SYSTEM_PROMPT + _build_krav_type_prompt_section(chapter)

    return [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]


# ---------------------------------------------------------------------
# Call wrapper
# ---------------------------------------------------------------------


# Type alias: callable matching Anthropic's messages.create signature
# for the fields we use. Tests can inject a fake client here.
_MessagesCreate = Callable[..., Any]


def call_lag3(
    profile: ProjectProfile,
    chapter: int,
    context: dict[str, SectionContext],
    model: str = DEFAULT_MODEL,
    *,
    cache: RequirementCache | None = None,
    client: Any = None,
    max_context_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
    skip_cache: bool = False,
) -> list[Requirement]:
    """Resolve Lag 3 requirements for one TEK17 chapter.

    Workflow:

    1. Build cache key from ``profile`` + ``chapter``.
    2. Check cache — return immediately on hit (no API call).
    3. Build prompt with :func:`build_chapter_prompt`.
    4. Lazy-import ``anthropic`` (only at this point — never before).
    5. Call the Messages API with ``model``.
    6. Parse response with :func:`parser.parse_llm_response`.
    7. Store result in cache.

    Parameters
    ----------
    profile : ProjectProfile
        Project being evaluated. Must already have derived params.
    chapter : int
        TEK17 chapter number.
    context : dict[str, SectionContext]
        Pre-loaded context from ``context_loader``.
    model : str
        Anthropic model identifier. Default: claude-sonnet-4-6 (Sonnet
        4.6, per DESIGN_PLAN designbeslutning 2).
    cache : RequirementCache | None
        Cache instance. ``None`` creates a default
        :class:`RequirementCache`. Pass a tmp-dir cache in tests.
    client : Any | None
        Pre-instantiated Anthropic client. If ``None``, a new one is
        created via ``anthropic.Anthropic()`` on cache miss. Tests
        should inject a mock here.
    max_context_chars : int
        Passed to ``build_chapter_prompt`` for token budget control.
    max_output_tokens : int
        ``max_tokens`` passed to ``client.messages.create``.
    skip_cache : bool
        If True, bypass the cache entirely (neither read nor write).
        Useful for benchmarking prompt iterations.

    Returns
    -------
    list[Requirement]
        Parsed requirements. May be empty if the LLM returned an
        empty ``"requirements"`` array.

    Raises
    ------
    ParseError
        Raised by :func:`parse_llm_response` if the response is not
        valid JSON in the expected shape.
    ImportError
        If ``anthropic`` is not installed and a real API call is
        required (i.e. cache miss *and* no injected client).
    """
    cache = cache if cache is not None else RequirementCache()
    params = profile.as_dict()

    if not skip_cache:
        cached = cache.get(chapter, params, relevant_params=_CACHE_RELEVANT_PARAMS)
        if cached is not None:
            return cached

    # Chunk large chapters into multiple prompts
    chunks = chunk_chapter_sections(context, chapter, max_chars=max_context_chars)

    all_requirements: list[Requirement] = []

    for chunk_context in chunks:
        if not chunk_context:
            continue

        messages = build_chapter_prompt(
            profile, chapter, chunk_context, max_context_chars=max_context_chars
        )
        system_text, user_messages = _split_system_from_messages(messages)

        # Lazy import: we only reach this line on cache miss, which means
        # the caller has already opted into --with-requirements. Offline
        # callers never touch this module at all because `call_lag3` is
        # only invoked via `engine.evaluate(with_requirements=True,
        # resolver=...)` where the resolver is wired up explicitly.
        if client is None:
            import anthropic  # noqa: PLC0415 — intentional lazy import

            client = anthropic.Anthropic()

        response = client.messages.create(
            model=model,
            max_tokens=max_output_tokens,
            system=system_text,
            messages=user_messages,
        )

        json_text = _extract_response_text(response)
        chunk_requirements = parse_llm_response(json_text)
        all_requirements.extend(chunk_requirements)

    if not skip_cache:
        cache.set(
            chapter,
            params,
            all_requirements,
            relevant_params=_CACHE_RELEVANT_PARAMS,
        )

    return all_requirements


# ---------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------


def _format_params(params: dict[str, Any]) -> str:
    """Format project parameters as a compact `key: value` list."""
    lines: list[str] = []
    for key in _PROMPT_PARAMS_ORDER:
        if key not in params:
            continue
        value = params[key]
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            value = "ja" if value else "nei"
        lines.append(f"- {key}: {value}")

    if not lines:
        return "(ingen prosjektparametere satt)"
    return "\n".join(lines)


def _filter_chapter_sections(
    context: dict[str, SectionContext], chapter: int
) -> dict[str, SectionContext]:
    """Return the subset of ``context`` belonging to ``chapter``.

    Skips sections with empty lovtekst AND empty veiledning (no signal
    to the LLM). Iteration order is preserved via a fresh ``dict``.
    """
    chapter_str = f"{chapter}-"
    result: dict[str, SectionContext] = {}
    for sec_id, ctx in context.items():
        if not sec_id.startswith(chapter_str):
            continue
        if not ctx.lovtekst and not ctx.veiledning:
            continue
        result[sec_id] = ctx
    return result


def _format_context_block(
    chapter_sections: dict[str, SectionContext],
    max_context_chars: int,
) -> str:
    """Assemble the lovtekst + veiledning block with a char budget.

    Strategy: always include full lovtekst. Veiledning is included
    greedily until the char budget is exhausted, with a floor of
    :data:`MIN_VEILEDNING_CHARS_PER_SECTION` per § so that every
    section gets *something*. Truncation keeps the prefix, since
    ``context_loader`` already sorts tables / preaksepterte ytelser
    to the front.
    """
    if not chapter_sections:
        return "(ingen seksjoner å evaluere)"

    # First pass: compute raw cost
    raw_lovtekst = sum(len(c.lovtekst) for c in chapter_sections.values())
    raw_veiledning = sum(len(c.veiledning) for c in chapter_sections.values())

    # Heuristic: overhead per section header ~200 chars
    overhead = 200 * len(chapter_sections)

    lovtekst_budget = raw_lovtekst  # always include in full
    available_for_veiledning = max(
        0, max_context_chars - lovtekst_budget - overhead
    )

    # Per-section veiledning cap
    if raw_veiledning <= available_for_veiledning:
        veiledning_caps = {
            sid: len(c.veiledning) for sid, c in chapter_sections.items()
        }
    else:
        # Proportional truncation, with a floor.
        n = len(chapter_sections)
        per_section_cap = max(
            MIN_VEILEDNING_CHARS_PER_SECTION,
            available_for_veiledning // max(n, 1),
        )
        veiledning_caps = {sid: per_section_cap for sid in chapter_sections}

    chunks: list[str] = []
    for sec_id, ctx in chapter_sections.items():
        cap = veiledning_caps.get(sec_id, MIN_VEILEDNING_CHARS_PER_SECTION)
        veiledning = ctx.veiledning
        truncated_note = ""
        if len(veiledning) > cap:
            veiledning = veiledning[:cap].rstrip()
            truncated_note = (
                f"\n\n[… veiledning kuttet ved {cap} tegn for å holde "
                f"tokenbudsjettet — tabeller/preaksepterte ytelser ligger "
                f"først i blokken]"
            )

        title = ctx.title or f"§ {sec_id}"
        chunk = (
            f"## § {sec_id} — {title}\n\n"
            f"### Forskriftstekst\n\n"
            f"{ctx.lovtekst or '(ikke funnet)'}\n\n"
            f"### Veiledning (DiBK)\n\n"
            f"{veiledning or '(ikke funnet)'}"
            f"{truncated_note}"
        )
        chunks.append(chunk)

    return "\n\n---\n\n".join(chunks)


# ---------------------------------------------------------------------
# Chunking for large chapters
# ---------------------------------------------------------------------


def chunk_chapter_sections(
    context: dict[str, SectionContext],
    chapter: int,
    max_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
) -> list[dict[str, SectionContext]]:
    """Split chapter sections into groups that fit within max_chars.

    Each group contains complete sections (never split mid-section).
    Groups are ordered by section_id so that the LLM sees sections in
    natural order.

    Parameters
    ----------
    context : dict[str, SectionContext]
        Full context dict (may contain sections from multiple chapters).
    chapter : int
        The chapter to chunk.
    max_chars : int
        Maximum combined lovtekst + veiledning chars per chunk.

    Returns
    -------
    list[dict[str, SectionContext]]
        One or more dicts, each a subset of the chapter's sections.
        If the chapter fits within max_chars, returns a single-element
        list.
    """
    chapter_sections = _filter_chapter_sections(context, chapter)
    if not chapter_sections:
        return [{}]

    # Sort sections by ID for deterministic order
    sorted_ids = sorted(chapter_sections.keys())

    chunks: list[dict[str, SectionContext]] = []
    current_chunk: dict[str, SectionContext] = {}
    current_chars = 0

    for sec_id in sorted_ids:
        ctx = chapter_sections[sec_id]
        section_chars = len(ctx.lovtekst) + len(ctx.veiledning)

        if current_chunk and (current_chars + section_chars) > max_chars:
            # Start a new chunk
            chunks.append(current_chunk)
            current_chunk = {}
            current_chars = 0

        current_chunk[sec_id] = ctx
        current_chars += section_chars

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def _split_system_from_messages(
    messages: list[dict[str, str]],
) -> tuple[str, list[dict[str, str]]]:
    """Split a mixed OpenAI-style messages list into Anthropic format.

    Anthropic's Messages API takes ``system`` as a top-level parameter
    separate from ``messages``. This helper extracts the single
    system message (if any) and returns it alongside the remaining
    user/assistant messages.
    """
    system_text = ""
    remaining: list[dict[str, str]] = []
    for msg in messages:
        if msg.get("role") == "system":
            system_text = msg.get("content", "")
        else:
            remaining.append(msg)
    return system_text, remaining


def _extract_response_text(response: Any) -> str:
    """Pull the text payload out of an Anthropic Messages API response.

    The response object has ``.content`` which is a list of content
    blocks; the ones we care about have ``.type == "text"`` and a
    ``.text`` attribute. Concatenate all text blocks.
    """
    content = getattr(response, "content", None)
    if content is None:
        return ""

    parts: list[str] = []
    for block in content:
        block_type = getattr(block, "type", None)
        if block_type == "text":
            text = getattr(block, "text", "")
            if text:
                parts.append(text)
        elif isinstance(block, dict) and block.get("type") == "text":
            # Accept dict-shaped blocks (e.g. from tests with mocks)
            text = block.get("text", "")
            if text:
                parts.append(text)
    return "".join(parts)


# ---------------------------------------------------------------------
# Convenience helpers (useful for manual iteration / Chat D testing)
# ---------------------------------------------------------------------


@dataclass
class PromptStats:
    """Diagnostic counts for a built prompt."""

    system_chars: int
    user_chars: int
    total_chars: int
    estimated_tokens: int
    num_sections: int

    def as_dict(self) -> dict[str, int]:
        return {
            "system_chars": self.system_chars,
            "user_chars": self.user_chars,
            "total_chars": self.total_chars,
            "estimated_tokens": self.estimated_tokens,
            "num_sections": self.num_sections,
        }


def prompt_stats(
    messages: Iterable[dict[str, str]],
    num_sections: int,
) -> PromptStats:
    """Compute char/token estimates for a prompt.

    Uses a crude 4-char-per-token estimate — good enough for iteration
    diagnostics, not for billing.
    """
    system_chars = 0
    user_chars = 0
    for msg in messages:
        content = msg.get("content", "")
        if msg.get("role") == "system":
            system_chars += len(content)
        else:
            user_chars += len(content)
    total = system_chars + user_chars
    return PromptStats(
        system_chars=system_chars,
        user_chars=user_chars,
        total_chars=total,
        estimated_tokens=total // 4,
        num_sections=num_sections,
    )
