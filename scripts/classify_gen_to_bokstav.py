#!/usr/bin/env python3
"""Classify documents mapped to [gen] to specific bokstaver.

Reads document content (title, body, frontmatter) and matches against
bokstav keywords to suggest reclassification. Uses tiered keywords:
- Strong keywords (weight 3.0): highly specific to the bokstav
- Normal keywords (weight 1.5): moderately specific
- Weak keywords (weight 0.5): only useful with other signals

Usage:
    python scripts/classify_gen_to_bokstav.py          # dry-run
    python scripts/classify_gen_to_bokstav.py --apply   # write updated files
"""

import json
import os
import re
import sys
import yaml


# ── Tiered keywords per section ──
# Each bokstav has: strong (weight 3.0), normal (weight 1.5), weak (weight 0.5)

SECTION_KEYWORDS = {
    # ═══════════════════════════════════════════════════════
    # SAK10 §4-3: Exemptions for sector-specific laws
    # Very specific — only classify if doc is ABOUT the sector exemption
    # ═══════════════════════════════════════════════════════
    "sak10_4_3": {
        "a": {
            "strong": ["veglov", "vegloven", "offentlig veganlegg", "statens vegvesen",
                       "§ 4-3 første ledd bokstav a", "§ 4-3 a"],
            "normal": ["veganlegg", "vegutbygging", "fylkeskommunalt veganlegg"],
            "weak": [],
        },
        "b": {
            "strong": ["vannfallrettighetsloven", "vassdragsreguleringsloven",
                       "vannressursloven", "§ 4-3 første ledd bokstav b", "§ 4-3 b"],
            "normal": ["vannkraftanlegg", "vassdragskonsesjon"],
            "weak": ["vannkraft", "vassdrag"],
        },
        "c": {
            "strong": ["energiloven", "anleggskonsesjon", "områdekonsesjon",
                       "fjernvarmekonsesjon", "§ 4-3 første ledd bokstav c", "§ 4-3 c"],
            "normal": ["vindkraftverk", "vindkraftanlegg", "kraftstasjon",
                       "trafostasjon", "kraftledning", "nettanlegg"],
            "weak": ["vindkraft", "vindturbin", "vindmølle"],
        },
        "d": {
            "strong": ["havenergilova", "§ 4-3 første ledd bokstav d", "§ 4-3 d"],
            "normal": ["fornybar energi til havs", "offshore energi"],
            "weak": [],
        },
        "e": {
            "strong": ["landbruksveiforskriften", "§ 4-3 første ledd bokstav e",
                       "§ 4-3 e"],
            "normal": ["landbruksvei", "landbruksveier", "skogbrukslova", "jordlova"],
            "weak": [],
        },
        "f": {
            "strong": ["akvakulturloven", "§ 4-3 første ledd bokstav f", "§ 4-3 f"],
            "normal": ["flytende akvakulturanlegg", "oppdrettsanlegg"],
            "weak": ["akvakultur"],
        },
        "g": {
            "strong": ["mineralloven", "§ 4-3 første ledd bokstav g", "§ 4-3 g"],
            "normal": ["steinbrudd", "massetak", "knuseverk", "sorteringsanlegg"],
            "weak": ["gruve", "bergverk"],
        },
        "h": {
            "strong": ["reindriftsloven", "reindriftsloven § 24",
                       "§ 4-3 første ledd bokstav h", "§ 4-3 h"],
            "normal": ["reingjerder", "reindriftsanlegg"],
            "weak": ["reindrift"],
        },
        "ledd2-b": {
            "strong": ["jernbaneloven", "jernbanetilsynet",
                       "§ 4-3 andre ledd bokstav b"],
            "normal": ["jernbaneanlegg", "sporvei", "tunnelbane"],
            "weak": [],
        },
        "_min_score": 4.0,  # High threshold for sector-specific
    },

    # ═══════════════════════════════════════════════════════
    # SAK10 §8-1: Ferdigstillelse (completion)
    # Ledd-based classification
    # ═══════════════════════════════════════════════════════
    "sak10_8_1": {
        "ledd1": {
            "strong": ["ferdigattest", "§ 8-1 første ledd"],
            "normal": ["ferdigstillelse av tiltak", "søke om ferdigattest",
                       "krav til ferdigattest", "utstede ferdigattest",
                       "vedtak om ferdigattest"],
            "weak": [],
        },
        "ledd2": {
            "strong": ["fdv-dokumentasjon", "fdv dokumentasjon",
                       "§ 8-1 andre ledd", "driftsfase dokumentasjon"],
            "normal": ["driftsinstruks", "vedlikeholdsplan",
                       "overlevering dokumentasjon", "driftsfasen"],
            "weak": ["fdv"],
        },
        "ledd3": {
            "strong": ["midlertidig brukstillatelse", "§ 8-1 tredje ledd"],
            "normal": ["bruk før ferdigattest", "gjenstående arbeid",
                       "ta i bruk før", "sikkerhetsnivå bruk"],
            "weak": ["brukstillatelse"],
        },
        "ledd4": {
            "strong": ["gjennomføringsplan ferdigattest", "§ 8-1 fjerde ledd",
                       "sluttrapport avfall"],
            "normal": ["samsvarserklæring", "kontrollerklæring",
                       "avfallsplan", "sluttrapport"],
            "weak": ["gjennomføringsplan"],
        },
        "ledd5": {
            "strong": ["oppdatert situasjonsplan", "oppdaterte tegninger",
                       "§ 8-1 femte ledd", "plassering som-bygget"],
            "normal": ["avvik fra tillatelse", "justeringer ferdigattest"],
            "weak": ["koordinater ferdig"],
        },
        "ledd6": {
            "strong": ["ferdigattest eldre byggesaker", "§ 8-1 sjette ledd",
                       "ferdigattest for tiltak fra", "eldre byggesaker"],
            "normal": ["pbl 1985", "overgangsbestemmelse ferdigattest",
                       "eldre byggesak ferdigattest"],
            "weak": [],
        },
        "_min_score": 3.0,
    },

    # ═══════════════════════════════════════════════════════
    # SAK10 §5-4: Søknadsdokumentasjon (application docs)
    # Bokstav a-q — each is a required type of information
    # ═══════════════════════════════════════════════════════
    "sak10_5_4": {
        "b": {
            "strong": ["matrikkelopplysninger", "gårdsnummer", "bruksnummer",
                       "§ 5-4 bokstav b"],
            "normal": ["eksisterende bebyggelse", "matrikkel",
                       "bygningsnummer"],
            "weak": [],
        },
        "c": {
            "strong": ["§ 5-4 bokstav c", "beskrivelse av tiltakets art"],
            "normal": ["tiltakets art", "bygningstype beskrivelse"],
            "weak": [],
        },
        "d": {
            "strong": ["grad av utnytting", "§ 5-4 bokstav d"],
            "normal": ["utnyttingsgrad", "bebygd areal", "bruksareal",
                       "bya", "bra beregning"],
            "weak": [],
        },
        "e": {
            "strong": ["§ 5-4 bokstav e", "plangrunnlag søknad"],
            "normal": ["forholdet til plangrunnlaget",
                       "kommuneplanens arealdel", "arealformål søknad"],
            "weak": ["plangrunnlag", "reguleringsplan"],
        },
        "f": {
            "strong": ["universell utforming", "§ 5-4 bokstav f"],
            "normal": ["arkitektonisk utforming", "visuelle kvaliteter"],
            "weak": ["estetikk"],
        },
        "g": {
            "strong": ["§ 5-4 bokstav g", "sikkerhet mot naturfare"],
            "normal": ["naturfare", "geoteknisk", "kvikkleire",
                       "skredfare", "flomfare"],
            "weak": [],
        },
        "h": {
            "strong": ["konsekvensanalyse", "§ 5-4 bokstav h",
                       "§ 9-4"],
            "normal": ["naturmangfoldsloven", "naturverdier"],
            "weak": [],
        },
        "i": {
            "strong": ["minsteavstand", "§ 5-4 bokstav i",
                       "avstand nabogrense søknad"],
            "normal": ["avstandskrav", "avstand til bebyggelse",
                       "kraftlinje avstand", "va-ledning avstand"],
            "weak": [],
        },
        "j": {
            "strong": ["§ 5-4 bokstav j", "vannforsyning søknad"],
            "normal": ["vannforsyning", "avløp", "overvann",
                       "vann og avløp", "tilknytning vann"],
            "weak": ["atkomst"],
        },
        "k": {
            "strong": ["dispensasjon søknad", "§ 5-4 bokstav k",
                       "dispensasjonssøknad"],
            "normal": ["behov for dispensasjon", "dispensasjon fra plan"],
            "weak": ["dispensasjon"],
        },
        "l": {
            "strong": ["forhåndskonferanse", "§ 5-4 bokstav l"],
            "normal": [],
            "weak": [],
        },
        "m": {
            "strong": ["§ 5-4 bokstav m", "tegninger søknad"],
            "normal": ["situasjonsplan", "fasadetegning", "plantegning",
                       "snittegning", "målestokk"],
            "weak": ["tegninger"],
        },
        "n": {
            "strong": ["nabovarsling", "nabovarsel", "§ 5-4 bokstav n"],
            "normal": ["nabomerknader", "gjenboer", "nabosamtykke",
                       "varsel naboer"],
            "weak": [],
        },
        "o": {
            "strong": ["andre myndigheter", "§ 5-4 bokstav o",
                       "sektormyndighet"],
            "normal": ["arbeidstilsynet", "samtykke myndighet",
                       "uttalelse fra myndighet"],
            "weak": [],
        },
        "p": {
            "strong": ["gjennomføringsplan søknad", "§ 5-4 bokstav p",
                       "§ 5-3"],
            "normal": [],
            "weak": ["gjennomføringsplan"],
        },
        "q": {
            "strong": ["ansvarsrett", "§ 5-4 bokstav q",
                       "ansvarsrettserklæring"],
            "normal": ["ansvarlig foretak", "erklæring ansvarsrett"],
            "weak": [],
        },
        "_min_score": 3.0,
    },

    # ═══════════════════════════════════════════════════════
    # TEK17 §1-2: Forskriftens anvendelse (scope)
    # Ledd-based — which building types get exemptions
    # ═══════════════════════════════════════════════════════
    "tek17_1_2": {
        "ledd1": {
            "strong": ["driftsbygning i landbruket", "driftsbygning landbruk",
                       "§ 1-2 første ledd"],
            "normal": ["driftsbygning", "landbruksbygning"],
            "weak": ["landbruk"],
        },
        "ledd2": {
            "strong": ["fritidsbolig med én boenhet", "§ 1-2 andre ledd",
                       "liten boenhet unntak"],
            "normal": ["fritidsbolig", "liten bolig", "hytte unntak tek17",
                       "70 m²", "50 m²"],
            "weak": ["hytte"],
        },
        "ledd3": {
            "strong": ["seterbruk", "husvære seter", "§ 1-2 tredje ledd"],
            "normal": ["seter", "støl"],
            "weak": [],
        },
        "ledd4": {
            "strong": ["konstruksjoner og anlegg", "§ 1-2 fjerde ledd"],
            "normal": [],
            "weak": [],
        },
        "ledd5": {
            "strong": ["midlertidige bygninger", "midlertidig bygning",
                       "§ 1-2 femte ledd"],
            "normal": ["brakke", "anleggsbrakke", "rigg og brakke",
                       "campingvogn plassering", "husvogn"],
            "weak": ["midlertidig"],
        },
        "ledd6": {
            "strong": ["studentbolig", "studentsamskipnad",
                       "§ 1-2 sjette ledd"],
            "normal": [],
            "weak": [],
        },
        "ledd7": {
            "strong": ["§ 1-2 sjuende ledd", "studentbolig tinglysing"],
            "normal": [],
            "weak": [],
        },
        "ledd8": {
            "strong": ["bruksendring fra tilleggsdel", "tilleggsdel til hoveddel",
                       "§ 1-2 åttende ledd", "§ 1-2 (8)"],
            "normal": ["bruksendring tilleggsdel", "hoveddel tilleggsdel"],
            "weak": ["bruksendring"],
        },
        "ledd9": {
            "strong": ["fritidsfartøy", "husbåt", "§ 1-2 niende ledd"],
            "normal": ["flytende bolig"],
            "weak": [],
        },
        "_min_score": 3.0,
    },

    # ═══════════════════════════════════════════════════════
    # TEK17 §7-2: Sikkerhet mot flom/stormflo
    # ═══════════════════════════════════════════════════════
    "tek17_7_2": {
        "ledd2": {
            "strong": ["sikkerhetsklasse f1", "sikkerhetsklasse f2",
                       "sikkerhetsklasse f3", "§ 7-2 andre ledd"],
            "normal": ["flomsonekart", "200-årsflom", "1000-årsflom",
                       "gjentaksintervall flom"],
            "weak": ["sikkerhetsklasse"],
        },
        "ledd3": {
            "strong": ["stormflo", "stormflokote", "§ 7-2 tredje ledd"],
            "normal": ["havnivåstigning", "kystflom"],
            "weak": [],
        },
        "ledd4": {
            "strong": ["§ 7-2 fjerde ledd", "kartlegging flomfare",
                       "flomanalyse"],
            "normal": ["flomfarekartlegging", "aktsomhetskart flom",
                       "nve flom", "flomsonekart"],
            "weak": [],
        },
        "ledd5": {
            "strong": ["sikringstiltak flom", "flomvern",
                       "§ 7-2 femte ledd"],
            "normal": ["flomtiltak"],
            "weak": ["sikringstiltak"],
        },
        "ledd5-a": {
            "strong": ["laveste gulvnivå", "§ 7-2 femte ledd bokstav a"],
            "normal": ["gulvnivå flom", "flomhøyde", "kotehøyde"],
            "weak": [],
        },
        "_min_score": 3.0,
    },

    # ═══════════════════════════════════════════════════════
    # TEK17 §7-3: Sikkerhet mot skred
    # ═══════════════════════════════════════════════════════
    "tek17_7_3": {
        "ledd2": {
            "strong": ["sikkerhetsklasse s1", "sikkerhetsklasse s2",
                       "sikkerhetsklasse s3", "§ 7-3 andre ledd"],
            "normal": ["kvikkleire", "områdeskred", "1000-årsskred",
                       "5000-årsskred", "tiltakskategori skred"],
            "weak": ["sikkerhetsklasse"],
        },
        "ledd3": {
            "strong": ["sikringstiltak skred", "skredvern",
                       "§ 7-3 tredje ledd"],
            "normal": ["skredtiltak"],
            "weak": ["sikringstiltak"],
        },
        "ledd3-a": {
            "strong": ["restskredfare", "nominell skredfare",
                       "§ 7-3 tredje ledd bokstav a"],
            "normal": ["skredfare etter tiltak"],
            "weak": ["skredfare"],
        },
        "ledd3-b": {
            "strong": ["skredlast", "§ 7-3 tredje ledd bokstav b"],
            "normal": ["bygning tåler skred", "dimensjonering skred"],
            "weak": [],
        },
        "_min_score": 3.0,
    },
}

# Section labels for readable output
SECTION_LABELS = {
    "sak10_4_3": {
        "a": "offentlige veganlegg (veglov)",
        "b": "vannkraftanlegg/vassdrag",
        "c": "elektrisk energi/fjernvarme (energiloven)",
        "d": "fornybar energi til havs",
        "e": "landbruksveier",
        "f": "akvakulturanlegg",
        "g": "steinbrudd/gruver/massetak",
        "h": "gjerder/anlegg reindrift",
        "ledd2-b": "jernbaneanlegg",
    },
    "sak10_8_1": {
        "ledd1": "ferdigattest — generelle regler",
        "ledd2": "driftsfase dokumentasjon",
        "ledd3": "midlertidig brukstillatelse",
        "ledd4": "gjennomføringsplan",
        "ledd5": "justeringer/oppdaterte tegninger",
        "ledd6": "ferdigattest eldre byggesaker",
    },
    "sak10_5_4": {
        "b": "eiendom", "c": "tiltakets art",
        "d": "størrelse/utnytting", "e": "plangrunnlag",
        "f": "universell utforming", "g": "naturfare",
        "h": "konsekvensanalyse", "i": "minsteavstand",
        "j": "atkomst/vann/avløp", "k": "dispensasjon",
        "l": "forhåndskonferanse", "m": "tegninger",
        "n": "nabovarsling", "o": "andre myndigheter",
        "p": "gjennomføringsplan", "q": "ansvarsrett",
    },
    "tek17_1_2": {
        "ledd1": "driftsbygninger landbruk",
        "ledd2": "fritidsbolig/liten bolig",
        "ledd3": "husvære seter/reindrift",
        "ledd4": "konstruksjoner og anlegg",
        "ledd5": "midlertidige bygninger",
        "ledd6": "studentboliger UU",
        "ledd7": "studentboliger tinglysing",
        "ledd8": "bruksendring tilleggsdel↔hoveddel",
        "ledd9": "fritidsfartøy/husbåter",
    },
    "tek17_7_2": {
        "ledd2": "sikkerhetsklasser F1/F2/F3",
        "ledd3": "stormflo",
        "ledd4": "kartlegging/dokumentasjon",
        "ledd5": "sikringstiltak",
        "ledd5-a": "laveste gulvnivå",
    },
    "tek17_7_3": {
        "ledd2": "sikkerhetsklasser S1/S2/S3",
        "ledd3": "sikringstiltak",
        "ledd3-a": "restskredfare",
        "ledd3-b": "bygning tåler skredlast",
    },
}


def load_hypergraph():
    """Load hypergraph nodes into a dict keyed by id."""
    with open("hypergraph.json") as f:
        hg = json.load(f)
    return {n["id"]: n for n in hg["nodes"]}


def read_document_text(node):
    """Read document title + body for classification."""
    parts = []

    label = node.get("label", "")
    if label:
        parts.append(label)

    title = node.get("title", "")
    if title and title != label:
        parts.append(title)

    conclusions = node.get("conclusions", [])
    if conclusions:
        parts.extend(conclusions)

    concepts = node.get("concepts", [])
    if concepts:
        parts.extend(concepts)

    content_path = node.get("content_path", "")
    if content_path and os.path.exists(content_path):
        try:
            with open(content_path) as f:
                content = f.read()
            if content.startswith("---"):
                end = content.find("---", 3)
                if end != -1:
                    body = content[end + 3:].strip()
                else:
                    body = content
            else:
                body = content
            # Use first 4000 chars for better classification
            parts.append(body[:4000])
        except Exception:
            pass

    snippet = node.get("text_snippet", "")
    if snippet:
        parts.append(snippet)

    return "\n".join(parts).lower()


def classify_document(doc_text, keywords_dict, section_name):
    """Score document against each bokstav's tiered keywords."""
    min_score = keywords_dict.get("_min_score", 3.0)
    scores = {}

    for bokstav, tiers in keywords_dict.items():
        if bokstav.startswith("_"):
            continue

        score = 0
        matched_keywords = []

        for tier, weight in [("strong", 3.0), ("normal", 1.5), ("weak", 0.5)]:
            for kw in tiers.get(tier, []):
                kw_lower = kw.lower()
                count = doc_text.count(kw_lower)
                if count > 0:
                    # Cap at 3 occurrences to prevent single-keyword dominance
                    capped = min(count, 3)
                    score += capped * weight
                    matched_keywords.append((kw, tier, count))

        if score > 0:
            scores[bokstav] = (score, matched_keywords)

    if not scores:
        return ["gen"], {}

    # Sort by score descending
    sorted_scores = sorted(scores.items(), key=lambda x: -x[1][0])

    # Apply minimum score threshold
    top_score = sorted_scores[0][1][0]
    if top_score < min_score:
        return ["gen"], {k: v[0] for k, v in scores.items()}

    # Take top match(es) — include secondary if >= 60% of top
    threshold = top_score * 0.6
    matches = []
    for bokstav, (score, _) in sorted_scores:
        if score >= threshold and score >= min_score:
            matches.append(bokstav)
        if len(matches) >= 2:  # Max 2 bokstaver per doc
            break

    if not matches:
        return ["gen"], {k: v[0] for k, v in scores.items()}

    return matches, {k: v[0] for k, v in scores.items()}


def main():
    apply_mode = "--apply" in sys.argv
    verbose = "--verbose" in sys.argv or "-v" in sys.argv

    nodes = load_hypergraph()

    targets = {
        "sak10_4_3": "data/sak10_4_3_bokstav_mapping.yaml",
        "sak10_8_1": "data/sak10_8_1_bokstav_mapping.yaml",
        "sak10_5_4": "data/sak10_5_4_bokstav_mapping.yaml",
        "tek17_1_2": "data/tek17_1_2_bokstav_mapping.yaml",
        "tek17_7_2": "data/tek17_7_2_bokstav_mapping.yaml",
        "tek17_7_3": "data/tek17_7_3_bokstav_mapping.yaml",
    }

    total_reclassified = 0
    total_kept_gen = 0

    for section_name, mapping_path in targets.items():
        with open(mapping_path) as f:
            mapping = yaml.safe_load(f)

        keywords = SECTION_KEYWORDS[section_name]
        labels = SECTION_LABELS[section_name]
        updated = {}
        reclassified = 0
        kept_gen = 0

        print(f"\n{'='*60}")
        print(f"  {section_name.upper()} ({len(mapping)} docs)")
        print(f"{'='*60}")

        for doc_id, current_bokstaver in sorted(mapping.items()):
            is_gen = current_bokstaver == ["gen"] or current_bokstaver == [{"gen"}]

            if not is_gen:
                updated[doc_id] = current_bokstaver
                continue

            # Non-document nodes always stay gen
            if doc_id.startswith("lov:"):
                updated[doc_id] = ["gen"]
                kept_gen += 1
                if verbose:
                    print(f"  KEEP gen: {doc_id} (law section ref)")
                continue

            # Look up node — try multiple ID forms
            node = None
            for try_id in [doc_id,
                           doc_id.replace("dok:data:", "data:"),
                           ("dok:" + doc_id) if not doc_id.startswith("dok:") else doc_id]:
                node = nodes.get(try_id)
                if node:
                    break

            if not node:
                # For DiBK guidance nodes, try direct content path
                if doc_id.startswith("data:dibk-veil"):
                    # These are guidance nodes — generally keep gen unless
                    # content is clearly about one specific bokstav
                    parts = doc_id.replace("data:dibk-veil-", "").split("-")
                    law = parts[0]
                    section = "-".join(parts[1:])
                    path = f"data/veileder/{law}/{law}-{section}.md"
                    if os.path.exists(path):
                        # Read content and try to classify
                        with open(path) as f:
                            content = f.read().lower()
                        node = {"label": f"DiBK veil {law} §{section}",
                                "content_path": path}
                    else:
                        updated[doc_id] = ["gen"]
                        kept_gen += 1
                        if verbose:
                            print(f"  KEEP gen: {doc_id} (guidance, no file)")
                        continue

            if not node:
                # Try partial match as last resort
                partial = doc_id.split(":")[-1]
                for nid in nodes:
                    if partial in nid:
                        node = nodes[nid]
                        break

            if not node:
                updated[doc_id] = ["gen"]
                kept_gen += 1
                if verbose:
                    print(f"  KEEP gen: {doc_id} (node not found)")
                continue

            # Read document text
            doc_text = read_document_text(node)
            if not doc_text or len(doc_text) < 20:
                updated[doc_id] = ["gen"]
                kept_gen += 1
                if verbose:
                    print(f"  KEEP gen: {doc_id} (no text)")
                continue

            # Classify
            matches, scores = classify_document(doc_text, keywords, section_name)

            if matches == ["gen"]:
                updated[doc_id] = ["gen"]
                kept_gen += 1
                if verbose:
                    score_str = ", ".join(
                        f"{k}={v:.1f}" for k, v in
                        sorted(scores.items(), key=lambda x: -x[1])[:3]
                    ) if scores else "no matches"
                    print(f"  KEEP gen: {doc_id} ({score_str})")
                    print(f"           {node.get('label', 'N/A')[:70]}")
            else:
                updated[doc_id] = matches
                reclassified += 1
                label_str = ", ".join(
                    f"{m} ({labels.get(m, m)})" for m in matches
                )
                score_str = ", ".join(
                    f"{k}={v:.1f}" for k, v in
                    sorted(scores.items(), key=lambda x: -x[1])[:4]
                )
                print(f"  → {doc_id}")
                print(f"    {node.get('label', 'N/A')[:70]}")
                print(f"    classified: [{label_str}]")
                if verbose:
                    print(f"    scores: {score_str}")

        print(f"\n  Summary: {reclassified} reclassified, {kept_gen} kept gen")
        total_reclassified += reclassified
        total_kept_gen += kept_gen

        if apply_mode and reclassified > 0:
            with open(mapping_path, "w") as f:
                yaml.dump(updated, f, default_flow_style=True,
                          allow_unicode=True, sort_keys=True, width=200)
            print(f"  Written to {mapping_path}")

    print(f"\n{'='*60}")
    print(f"  TOTAL: {total_reclassified} reclassified, {total_kept_gen} kept gen")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
