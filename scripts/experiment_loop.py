#!/usr/bin/env python3
"""
Autonom eksperiment-loop for søkeoptimalisering.

Kjører Fase A (gold doc refresh) eller Fase B (søkeoptimalisering)
med innebygde guardrails fra tasks/lessons.md.

Guardrails:
- Nekter å kjøre på hovedbranch (lessons: branch-sikkerhet)
- Setter baseline ETTER rebuild, FØR måling (lessons: baseline-drift)
- Én endring per eksperiment (lessons: attribusjon)
- Logger alt til results.jsonl (append-only)
- Regression-terskler fra eckhoff_judge.py
- BM25 full-content kun for document-type (lessons: regresjon)
- Skiller Fase A og Fase B (lessons: Goodhart-effekt)

Bruk:
    python scripts/experiment_loop.py measure              # Vis nåværende metrikker
    python scripts/experiment_loop.py baseline              # Sett ny baseline
    python scripts/experiment_loop.py check                 # Mål delta mot baseline
    python scripts/experiment_loop.py log "beskrivelse"     # Logg et eksperiment
    python scripts/experiment_loop.py status                # Vis loop-status
    python scripts/experiment_loop.py guardrails            # Vis aktive guardrails
    python scripts/experiment_loop.py rebuild               # Rebuild + ny baseline
    python scripts/experiment_loop.py cycle "beskrivelse"   # Full cycle: check + log

Typisk arbeidsflyt:
    1. experiment_loop.py baseline          # Sett baseline FØR endring
    2. <gjør ÉN endring>
    3. experiment_loop.py rebuild           # Rebuild graf (UTEN å resette baseline)
    4. experiment_loop.py cycle "beskrivelse"  # Mål delta + logg + anbefaling
    5. git commit / git checkout .          # Behold eller revert
    6. experiment_loop.py baseline          # Sett ny baseline ETTER commit
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tests"))

BASELINE_PATH = REPO_ROOT / "results" / "eckhoff_baseline.json"
LOG_PATH = REPO_ROOT / "results.jsonl"
PROTECTED_BRANCHES = {
    "master", "main",
    "claude/claude-md-mlggpmni6yvbnv90-NmAkK",
}

# Regression thresholds (from eckhoff_judge.py + lessons learned)
REGRESSION_THRESHOLDS = {
    "recall": -0.02,
    "eckhoff_score": -0.01,
}

# ── Guardrails ──

GUARDRAILS = [
    {
        "id": "branch-safety",
        "rule": "Nekter å kjøre på hovedbranch eller protected branches",
        "source": "CLAUDE.md: Sikkerhetsregler",
    },
    {
        "id": "baseline-after-rebuild",
        "rule": "Sett baseline ETTER siste rebuild, evaluer umiddelbart etter",
        "source": "lessons.md: 2026-03-13 Baseline-drift",
    },
    {
        "id": "one-change-per-experiment",
        "rule": "Aldri endre to ting samtidig — attribusjon krever isolasjon",
        "source": "lessons.md: 2026-03-13 Skille mellom endringer",
    },
    {
        "id": "no-bm25-fullcontent-nonDocument",
        "rule": "BM25 full-content indeksering kun for document-type. "
                "Rettspraksis/forarbeider/rundskriv gir regresjon.",
        "source": "lessons.md: 2026-03-14 Full-content BM25 regresjon",
    },
    {
        "id": "no-rundskriv-section-parsing",
        "rule": "Ikke bruk aggressiv §-parsing for rundskriv — gir støy",
        "source": "lessons.md: 2026-03-13 Rundskriv §-parsing regresjon",
    },
    {
        "id": "confidence-gated-boost",
        "rule": "Bruk multi-kanal bekreftelse for Eckhoff-boost, ikke flat boost",
        "source": "lessons.md: 2026-03-13 Flat Eckhoff-boost regresjon",
    },
    {
        "id": "gold-docs-separate-commits",
        "rule": "Aldri endre gold docs og søkekode i samme commit",
        "source": "lessons.md: 2026-03-13 Skille benchmark fra søkeendringer",
    },
    {
        "id": "gold-docs-coevolve",
        "rule": "Gold docs MÅ oppdateres etter grafberikelse (>50 kanter, "
                "nye kildetyper, eckhoff-platå i 3+ iterasjoner)",
        "source": "lessons.md: 2026-03-13 Goodhart-effekt",
    },
    {
        "id": "gold-docs-manual-review",
        "rule": "Nye gold docs MÅ vurderes manuelt mot spørsmålet. "
                "Automatisk recall-forbedring er meningsløs hvis nye gold docs "
                "ikke er genuint bedre kilder enn de gamle. Sammenlign FØR- og "
                "ETTER-dokumentene opp mot hva spørsmålet faktisk handler om.",
        "source": "Brukerinstruks 2026-03-14",
    },
    {
        "id": "rettspraksis-audit-safe",
        "rule": "Rettspraksis §-koblingsaudit er lavrisiko høy-gevinst. "
                "Sjekk conclusions + body-tekst mot related-felt.",
        "source": "lessons.md: 2026-03-14 Rettspraksis §-koblingsaudit",
    },
    {
        "id": "brede-paragrafer-bottleneck",
        "rule": "For §§ med >100 docs, bruk §-koblingsfikser fremfor "
                "algoritmeendringer. RRF-dilution løses ikke av scoring-justeringer.",
        "source": "lessons.md: 2026-03-14 Brede §§ bottleneck",
    },
    {
        "id": "print-all-tier-content",
        "rule": "Ikke kast tier-inndelt innhold i hovedkonteksten. "
                "resolve_question_broad() har innebygd budsjettbegrensning.",
        "source": "lessons.md: 2026-03-07 Metadata-only kastet innhold",
    },
    {
        "id": "no-subagents-for-questions",
        "rule": "Aldri bruk subagenter for spørsmålsoppslag — output >25k tokens",
        "source": "lessons.md: 2026-03-07 Subagent output-overflow",
    },
    {
        "id": "ratio-decidendi-only",
        "rule": "related = §§ som AVGJØR saken (ratio decidendi), "
                "ikke §§ fra sakskontekst/bakgrunn",
        "source": "lessons.md: 2026-03-14 Systematiske klassifiseringsfeil",
    },
]


def check_branch_safety() -> bool:
    """Verify we're not on a protected branch."""
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        branch = result.stdout.strip()
    except Exception:
        print("  ADVARSEL: Kunne ikke sjekke git branch")
        return True

    if branch in PROTECTED_BRANCHES:
        print(f"\n  STOPP: Du er på protected branch '{branch}'.")
        print(f"  Eksperimenter kjøres ALDRI på hovedbranchen.")
        print(f"  Bytt til autoresearch/* eller annen feature-branch.")
        return False
    return True


def check_uncommitted_changes() -> dict:
    """Check for uncommitted changes and return status info."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        changes = result.stdout.strip().split("\n") if result.stdout.strip() else []
        return {
            "has_changes": len(changes) > 0,
            "count": len(changes),
            "files": changes[:10],
        }
    except Exception:
        return {"has_changes": False, "count": 0, "files": []}


# ── Metrics ──

def run_eckhoff_judge(set_baseline: bool = False, no_review: bool = True) -> dict:
    """Run eckhoff_judge.py and parse aggregate metrics."""
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "eckhoff_judge.py")]
    if set_baseline:
        cmd.append("--set-baseline")
    if no_review:
        cmd.append("--no-review")
    cmd.append("--diff-only")

    result = subprocess.run(
        cmd, capture_output=True, text=True, cwd=REPO_ROOT,
        timeout=300,
    )

    output = result.stdout + result.stderr

    # Parse aggregate metrics from output
    # Format varies: with baseline "name  0.489  0.490 +  0.000  ok"
    #                without baseline "name  0.489"
    metrics = {}
    lines = output.split("\n")
    in_aggregate = False
    metric_names = {"eckhoff_score", "recall", "mrr", "findability",
                    "eckhoff_ndcg", "breadth", "top5_diversity"}
    for line in lines:
        if "AGGREGERT" in line:
            in_aggregate = True
            continue
        if in_aggregate and line.strip().startswith("---"):
            continue
        if in_aggregate:
            stripped = line.strip()
            parts = stripped.split()
            if parts and parts[0] in metric_names:
                name = parts[0]
                # Extract all floats from the rest of the line
                floats = re.findall(r'[+-]?\d+\.\d+', stripped[len(name):])
                try:
                    if len(floats) >= 3:
                        metrics[name] = {
                            "baseline": float(floats[0]),
                            "current": float(floats[1]),
                            "delta": float(floats[2]),
                        }
                    elif len(floats) >= 1:
                        metrics[name] = {
                            "current": float(floats[0]),
                        }
                except (ValueError, IndexError):
                    pass
        if "VERDICT" in line:
            metrics["_verdict"] = line.strip()
            in_aggregate = False

    metrics["_raw_output"] = output
    metrics["_returncode"] = result.returncode
    return metrics


def run_build_hypergraph() -> bool:
    """Rebuild hypergraph.json. Returns True on success."""
    print("  Rebuilding hypergraph.json...")
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build_hypergraph.py")],
        capture_output=True, text=True, cwd=REPO_ROOT,
        timeout=600,
    )
    if result.returncode != 0:
        print(f"  FEIL: build_hypergraph.py feilet:")
        print(result.stderr[-500:] if result.stderr else "(ingen stderr)")
        return False
    print("  Rebuild fullført.")
    return True


# ── Commands ──

def cmd_measure():
    """Show current metrics without baseline comparison."""
    print(f"\n{'=' * 70}")
    print(f"  NÅVÆRENDE METRIKKER")
    print(f"{'=' * 70}")

    metrics = run_eckhoff_judge(no_review=True)
    if metrics.get("_returncode", 1) != 0:
        print("  FEIL: eckhoff_judge.py feilet")
        return

    for name in ("recall", "eckhoff_score", "mrr", "eckhoff_ndcg",
                  "breadth", "top5_diversity", "findability"):
        m = metrics.get(name, {})
        if "current" in m:
            if "baseline" in m:
                delta = m["delta"]
                sign = "+" if delta >= 0 else ""
                print(f"  {name:<20} {m['baseline']:.3f} → {m['current']:.3f} "
                      f"({sign}{delta:.3f})")
            else:
                print(f"  {name:<20} {m['current']:.3f}")

    if "_verdict" in metrics:
        print(f"\n  {metrics['_verdict']}")


def cmd_baseline():
    """Set new baseline."""
    if not check_branch_safety():
        sys.exit(1)

    print(f"\n  Setter ny baseline...")
    metrics = run_eckhoff_judge(set_baseline=True, no_review=True)
    if metrics.get("_returncode", 1) != 0:
        print("  FEIL: Kunne ikke sette baseline")
        sys.exit(1)

    print(f"  Baseline lagret til {BASELINE_PATH}")
    for name in ("recall", "eckhoff_score", "mrr"):
        m = metrics.get(name, {})
        if "current" in m:
            print(f"    {name}: {m['current']:.3f}")


def cmd_check():
    """Measure delta against baseline. Warn on regression."""
    if not BASELINE_PATH.exists():
        print("  Ingen baseline funnet. Kjør 'experiment_loop.py baseline' først.")
        sys.exit(1)

    print(f"\n{'=' * 70}")
    print(f"  DELTA MOT BASELINE")
    print(f"{'=' * 70}")

    metrics = run_eckhoff_judge(no_review=True)
    if metrics.get("_returncode", 1) != 0:
        print("  FEIL: eckhoff_judge.py feilet")
        sys.exit(1)

    regressions = []
    for name in ("recall", "eckhoff_score", "mrr", "eckhoff_ndcg",
                  "breadth", "top5_diversity", "findability"):
        m = metrics.get(name, {})
        if "delta" in m:
            delta = m["delta"]
            sign = "+" if delta >= 0 else ""
            threshold = REGRESSION_THRESHOLDS.get(name)
            marker = ""
            if threshold and delta < threshold:
                marker = "  ← REGRESJON"
                regressions.append(name)
            elif delta > abs(threshold or 0.01):
                marker = "  ← FORBEDRING"
            print(f"  {name:<20} {m['baseline']:.3f} → {m['current']:.3f} "
                  f"({sign}{delta:.3f}){marker}")

    if "_verdict" in metrics:
        print(f"\n  {metrics['_verdict']}")

    if regressions:
        print(f"\n  ADVARSEL: Regresjon i {', '.join(regressions)}")
        print(f"  Anbefaling: Revert endringene (git checkout .)")
    else:
        print(f"\n  Ingen regresjon detektert.")

    return metrics


def cmd_rebuild():
    """Rebuild hypergraph.json uten å endre baseline.

    Baseline settes SEPARAT — enten FØR endring (for å ha sammenligningsgrunnlag)
    eller ETTER commit (for å starte neste eksperiment med ren tilstand).
    Se guardrail 'baseline-after-rebuild': baseline og hypergraph.json må være
    i sync, men rebuild alene skal IKKE resette sammenligningsgrunnlaget.
    """
    if not check_branch_safety():
        sys.exit(1)

    if not run_build_hypergraph():
        sys.exit(1)

    print("  Rebuild ferdig. Kjør 'check' for å måle delta mot baseline.")
    print("  Etter commit: kjør 'baseline' for å oppdatere sammenligningsgrunnlaget.")


def cmd_log(description: str, phase: str = "B", metrics: dict | None = None):
    """Log an experiment result to results.jsonl.

    If metrics is provided (e.g. from cmd_cycle), reuses them instead of
    running eckhoff_judge a second time (~2 min saved).
    """
    if not BASELINE_PATH.exists():
        print("  Ingen baseline — kan ikke logge uten referansepunkt.")
        sys.exit(1)

    if metrics is None:
        metrics = run_eckhoff_judge(no_review=True)
    git_status = check_uncommitted_changes()

    try:
        branch_result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        branch = branch_result.stdout.strip()
    except Exception:
        branch = "unknown"

    try:
        commit_result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        commit = commit_result.stdout.strip()
    except Exception:
        commit = "unknown"

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "phase": phase,
        "description": description,
        "branch": branch,
        "commit": commit,
        "has_uncommitted_changes": git_status["has_changes"],
        "metrics": {},
        "verdict": metrics.get("_verdict", ""),
    }

    for name in ("recall", "eckhoff_score", "mrr", "eckhoff_ndcg",
                  "breadth", "top5_diversity", "findability"):
        m = metrics.get(name, {})
        if m:
            entry["metrics"][name] = m

    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(f"\n  Logget til {LOG_PATH}:")
    print(f"    Beskrivelse: {description}")
    print(f"    Fase: {phase}")
    print(f"    Branch: {branch} ({commit})")
    for name in ("recall", "eckhoff_score", "mrr"):
        m = entry["metrics"].get(name, {})
        if "delta" in m:
            sign = "+" if m["delta"] >= 0 else ""
            baseline_val = m.get("baseline")
            baseline_str = f"{baseline_val:.3f}" if isinstance(baseline_val, (int, float)) else "?"
            print(f"    {name}: {baseline_str} → "
                  f"{m['current']:.3f} ({sign}{m['delta']:.3f})")
    if entry["verdict"]:
        print(f"    Verdict: {entry['verdict']}")


def cmd_cycle(description: str, phase: str = "B"):
    """Full cycle: check delta + log result (single eckhoff_judge run)."""
    if not check_branch_safety():
        sys.exit(1)

    metrics = cmd_check()
    print()
    cmd_log(description, phase=phase, metrics=metrics)

    # Suggest action based on metrics
    regressions = []
    for name, threshold in REGRESSION_THRESHOLDS.items():
        m = (metrics or {}).get(name, {})
        if "delta" in m and m["delta"] < threshold:
            regressions.append(name)

    if regressions:
        print(f"\n  ANBEFALING: REVERT (regresjon i {', '.join(regressions)})")
        print(f"    git checkout -- byggsok/ scripts/ data/")
    else:
        print(f"\n  ANBEFALING: BEHOLD endringen")
        print(f"    git add <endrede filer>")
        print(f"    git commit -m \"{description}\"")
        print(f"    python scripts/experiment_loop.py baseline  # Ny baseline")


def cmd_status():
    """Show loop status: branch, baseline, log count, guardrail summary."""
    print(f"\n{'=' * 70}")
    print(f"  LOOP STATUS")
    print(f"{'=' * 70}")

    # Branch
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        branch = result.stdout.strip()
        safe = branch not in PROTECTED_BRANCHES
        print(f"  Branch: {branch} ({'OK' if safe else 'PROTECTED — STOPP'})")
    except Exception:
        print(f"  Branch: (kunne ikke sjekke)")

    # Uncommitted changes
    status = check_uncommitted_changes()
    if status["has_changes"]:
        print(f"  Uncommitted: {status['count']} filer endret")
    else:
        print(f"  Uncommitted: ingen endringer")

    # Baseline
    if BASELINE_PATH.exists():
        mtime = datetime.fromtimestamp(
            BASELINE_PATH.stat().st_mtime, tz=timezone.utc
        )
        baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
        n_cases = len(baseline.get("cases", {}))
        print(f"  Baseline: {n_cases} cases (oppdatert {mtime:%Y-%m-%d %H:%M} UTC)")
    else:
        print(f"  Baseline: MANGLER — kjør 'experiment_loop.py baseline'")

    # Experiment log
    if LOG_PATH.exists():
        with open(LOG_PATH, encoding="utf-8") as f:
            entries = [json.loads(line) for line in f if line.strip()]
        n_total = len(entries)
        n_phase_a = sum(1 for e in entries if e.get("phase") == "A")
        n_phase_b = sum(1 for e in entries if e.get("phase") == "B")
        print(f"  Eksperimenter logget: {n_total} (Fase A: {n_phase_a}, Fase B: {n_phase_b})")

        if entries:
            last = entries[-1]
            print(f"  Siste: \"{last['description']}\" ({last['timestamp'][:16]})")
    else:
        print(f"  Eksperimenter logget: 0 (results.jsonl finnes ikke)")

    # Active guardrails
    print(f"\n  Aktive guardrails: {len(GUARDRAILS)}")


def cmd_guardrails():
    """Print all active guardrails with sources."""
    print(f"\n{'=' * 70}")
    print(f"  GUARDRAILS ({len(GUARDRAILS)} aktive)")
    print(f"{'=' * 70}")

    for g in GUARDRAILS:
        print(f"\n  [{g['id']}]")
        print(f"    Regel: {g['rule']}")
        print(f"    Kilde: {g['source']}")


def cmd_history(n: int = 10):
    """Show last N experiment log entries."""
    if not LOG_PATH.exists():
        print("  Ingen eksperimenter logget ennå.")
        return

    with open(LOG_PATH, encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]

    if not entries:
        print("  Ingen eksperimenter logget ennå.")
        return

    show = entries[-n:]
    print(f"\n{'=' * 70}")
    print(f"  SISTE {len(show)} EKSPERIMENTER")
    print(f"{'=' * 70}")

    for i, e in enumerate(show, 1):
        ts = e["timestamp"][:16]
        desc = e["description"][:50]
        phase = e.get("phase", "?")
        recall = e.get("metrics", {}).get("recall", {})
        eckhoff = e.get("metrics", {}).get("eckhoff_score", {})

        recall_str = ""
        if "delta" in recall:
            sign = "+" if recall["delta"] >= 0 else ""
            recall_str = f"recall {sign}{recall['delta']:.3f}"

        eckhoff_str = ""
        if "delta" in eckhoff:
            sign = "+" if eckhoff["delta"] >= 0 else ""
            eckhoff_str = f"eckhoff {sign}{eckhoff['delta']:.3f}"

        metric_str = ", ".join(filter(None, [recall_str, eckhoff_str]))
        print(f"  {i}. [{phase}] {ts} — {desc}")
        if metric_str:
            print(f"     {metric_str}")
        verdict = e.get("verdict", "")
        if verdict:
            print(f"     {verdict}")


def cmd_review(case_idx: int | None = None):
    """Show gold docs vs actual results for manual quality review.

    For Phase A (gold doc refresh): viser hva søket finner vs. hva gold docs sier
    er riktig. Lar brukeren manuelt vurdere om nye kandidater er genuint bedre
    kilder enn eksisterende gold docs for hvert spørsmål.

    Guardrail: gold-docs-manual-review — nye gold docs MÅ vurderes manuelt.
    """
    from test_broad_benchmark import ALL_CASES
    from byggsok.hypergraph_query import HypergraphQuery

    hq = HypergraphQuery()

    cases = ALL_CASES
    start = 0
    if case_idx is not None:
        cases = [ALL_CASES[case_idx]]
        start = case_idx

    print(f"\n{'=' * 80}")
    print(f"  MANUELL GOLD DOC-VURDERING — Fase A")
    print(f"  Guardrail: Nye gold docs MÅ vurderes manuelt mot spørsmålet.")
    print(f"  Spørsmål å stille: Er de nye kandidatene genuint bedre juridiske")
    print(f"  kilder enn eksisterende gold docs for akkurat DETTE spørsmålet?")
    print(f"{'=' * 80}")

    for i, case in enumerate(cases):
        idx = start + i
        q = case["question"]
        gold_ids = set(g.replace("_", "-") for g in case["gold_docs"])

        results = hq.resolve_question_broad(
            case["sections"],
            case["themes"] or None,
            keywords=case["keywords"],
            limit=15,
            top_n_full_content=0,
            disable_injection=True,
        )
        result_ids = {r["id"].replace("_", "-") for r in results}

        found_gold = gold_ids & result_ids
        missing_gold = gold_ids - result_ids
        new_candidates = result_ids - gold_ids

        # Only show cases where there's a mismatch worth reviewing
        if not missing_gold and not new_candidates:
            continue

        recall = len(found_gold) / len(gold_ids) if gold_ids else 1.0

        print(f"\n  {'━' * 76}")
        print(f"  CASE {idx} (recall {recall:.2f}): {q}")
        print(f"  Seksjoner: {', '.join(case['sections'])}")
        print(f"  {'━' * 76}")

        if found_gold:
            print(f"\n  GOLD DOCS FUNNET ({len(found_gold)}):")
            for r in results:
                rid = r["id"].replace("_", "-")
                if rid in found_gold:
                    rank = next(j+1 for j, x in enumerate(results) if x["id"].replace("_", "-") == rid)
                    print(f"    ✓ [rank {rank}] {r['id']} [{r.get('type','')}]")
                    print(f"      {r.get('label', '')[:80]}")

        if missing_gold:
            print(f"\n  GOLD DOCS IKKE FUNNET ({len(missing_gold)}):")
            for gid in sorted(missing_gold):
                node = hq.node(gid) or hq.node(gid.replace("-", "_"))
                label = node.get("label", "(ukjent)") if node else "(ikke i graf)"
                ntype = node.get("type", "?") if node else "?"
                print(f"    ✗ {gid} [{ntype}]")
                print(f"      {label[:80]}")

        if new_candidates:
            print(f"\n  NYE KANDIDATER (i resultater, ikke gold doc) ({len(new_candidates)}):")
            for r in results:
                rid = r["id"].replace("_", "-")
                if rid in new_candidates:
                    rank = next(j+1 for j, x in enumerate(results) if x["id"].replace("_", "-") == rid)
                    print(f"    ? [rank {rank}, score={r.get('relevance_score',0)}] "
                          f"{r['id']} [{r.get('type','')}]")
                    print(f"      {r.get('label', '')[:80]}")
                    snippet = r.get("text_snippet", "")
                    if snippet:
                        print(f"      «{snippet[:150]}»")

        print(f"\n  VURDER: Er noen av kandidatene genuint bedre juridiske kilder")
        print(f"  for dette spørsmålet enn de manglende gold docs?")
        print(f"  Bør gold docs oppdateres, eller er søkemotoren problemet?")


def cmd_phase_a_triggers():
    """Check if Phase A (gold doc refresh) is warranted."""
    print(f"\n{'=' * 70}")
    print(f"  FASE A TRIGGERE")
    print(f"{'=' * 70}")

    triggers = []

    if LOG_PATH.exists():
        with open(LOG_PATH, encoding="utf-8") as f:
            entries = [json.loads(line) for line in f if line.strip()]

        # Check for eckhoff_score plateau in last 3 Phase B experiments
        phase_b = [e for e in entries if e.get("phase") == "B"]
        if len(phase_b) >= 3:
            last_3 = phase_b[-3:]
            deltas = []
            for e in last_3:
                es = e.get("metrics", {}).get("eckhoff_score", {})
                if "delta" in es:
                    deltas.append(abs(es["delta"]))
            if deltas and all(d < 0.005 for d in deltas):
                triggers.append(
                    "eckhoff_score platå i siste 3 Fase B-eksperimenter "
                    f"(deltas: {[f'{d:.3f}' for d in deltas]})"
                )

        # Check if Phase A has ever been run
        phase_a_entries = [e for e in entries if e.get("phase") == "A"]
        if not phase_a_entries:
            triggers.append("Ingen Fase A har blitt kjørt ennå")
    else:
        triggers.append("Ingen eksperimenter logget — start med baseline")

    if triggers:
        print(f"\n  Triggere aktive ({len(triggers)}):")
        for t in triggers:
            print(f"    - {t}")
        print(f"\n  ANBEFALING: Vurder Fase A (gold doc refresh)")
        print(f"  Se TASKS.md 'Fase A: Gold doc refresh' for prosedyre")
    else:
        print(f"\n  Ingen triggere aktive — fortsett Fase B")


# ── Main ──

def main():
    parser = argparse.ArgumentParser(
        description="Autonom eksperiment-loop for søkeoptimalisering",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Kommandoer:
  measure               Vis nåværende metrikker
  baseline              Sett ny baseline
  check                 Mål delta mot baseline
  log BESKRIVELSE       Logg et eksperiment
  cycle BESKRIVELSE     Full cycle: check + log + anbefaling
  rebuild               Rebuild hypergraph + ny baseline
  status                Vis loop-status
  guardrails            Vis aktive guardrails
  history [N]           Vis siste N eksperimenter
  triggers              Sjekk Fase A-triggere
  review [CASE]         Manuell gold doc-vurdering (Fase A)

Typisk arbeidsflyt:
  1. experiment_loop.py baseline
  2. <gjør ÉN endring>
  3. experiment_loop.py rebuild          # om grafendring
  4. experiment_loop.py cycle "beskrivelse"
  5. git commit / git checkout .
""",
    )
    parser.add_argument("command", choices=[
        "measure", "baseline", "check", "log", "cycle",
        "rebuild", "status", "guardrails", "history", "triggers",
        "review",
    ])
    parser.add_argument("description", nargs="?", default="",
                        help="Beskrivelse av eksperimentet (for log/cycle)")
    parser.add_argument("--phase", choices=["A", "B"], default="B",
                        help="Fase: A (gold doc refresh) eller B (søkeoptimalisering)")
    parser.add_argument("-n", type=int, default=10,
                        help="Antall oppføringer for history")

    args = parser.parse_args()

    if args.command == "measure":
        cmd_measure()
    elif args.command == "baseline":
        cmd_baseline()
    elif args.command == "check":
        cmd_check()
    elif args.command == "log":
        if not args.description:
            print("  FEIL: 'log' krever en beskrivelse")
            sys.exit(1)
        cmd_log(args.description, phase=args.phase)
    elif args.command == "cycle":
        if not args.description:
            print("  FEIL: 'cycle' krever en beskrivelse")
            sys.exit(1)
        cmd_cycle(args.description, phase=args.phase)
    elif args.command == "rebuild":
        cmd_rebuild()
    elif args.command == "status":
        cmd_status()
    elif args.command == "guardrails":
        cmd_guardrails()
    elif args.command == "history":
        cmd_history(n=args.n)
    elif args.command == "triggers":
        cmd_phase_a_triggers()
    elif args.command == "review":
        case_num = int(args.description) if args.description else None
        cmd_review(case_idx=case_num)


if __name__ == "__main__":
    main()
