"""Recall-accuracy evaluation for the memory system (owner request 2026-08-21).

The question this answers, quarterly: *of the facts the system claims to
remember, how many can the agent actually produce when asked in a fresh
conversation?* The capture funnel (dream.py, same day) measures facts going
IN; this measures facts coming OUT — together they bracket the memory
system end to end.

Pure logic only — sampling, question forming, scoring, report building.
The driver that talks to the live server is ``scripts/dev/
memory_recall_eval.py``; keeping this half pure makes every rule herein
unit-testable without a vault or an LLM.

Scoring is DETERMINISTIC (token overlap between the fact's object and the
agent's answer) rather than LLM-as-judge, on purpose for v1: it is free,
reproducible run-to-run, and cannot drift with a judge model. The known
cost is paraphrase blindness ("56-foot" vs "17 m") — mitigated by keeping
the full answers in the report for a human eyeball, and marking the
middle band PARTIAL instead of forcing a binary. A judge can be added
later WITHOUT invalidating old scorecards, since raw answers are stored.
"""
from __future__ import annotations

import logging
import random
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from agntspace.infra.language_patterns import load_keywords, resolve_pattern_path

log = logging.getLogger(__name__)

# Strategy lives in the `_meta/memory-recall-eval` engine skill (Rule 12):
# which predicates are too weak to probe, and which slug tokens are
# structural glue with no recall signal. Both are multilingual/ontology
# content, not code — tune the YAML, never this module.
_SKILL = "_meta/memory-recall-eval/config"
_STOP_TOKENS_FILE = f"{_SKILL}/stop-tokens.yaml"
_WEAK_PREDICATES_FILE = f"{_SKILL}/weak-predicates.yaml"
_STRATA_FILE = f"{_SKILL}/strata.yaml"


@lru_cache(maxsize=1)
def stop_tokens() -> frozenset[str]:
    """Slug tokens removed before overlap scoring (articles, conjunctions,
    copulas — {lang: [words]} in stop-tokens.yaml, flattened). Empty is a
    packaging fault, not a valid policy: warned, never silent."""
    toks = frozenset(load_keywords(_STOP_TOKENS_FILE))
    if not toks:
        log.warning("recall_eval: %s loaded EMPTY — scoring runs with no stop glue", _STOP_TOKENS_FILE)
    return toks


@lru_cache(maxsize=1)
def weak_predicates() -> frozenset[str]:
    """Predicates never sampled as probes — "related_to" recall proves
    nothing about retained MEANING, and infra edges aren't user memories."""
    preds = frozenset(load_keywords(_WEAK_PREDICATES_FILE))
    if not preds:
        log.warning("recall_eval: %s loaded EMPTY — every predicate is probeable", _WEAK_PREDICATES_FILE)
    return preds

# Strata (2026-08-21, after the first run): a random sample of the graph is
# ~85 % documents / skills / agents, so an unstratified recall rate mostly
# measures the agent's self-knowledge — the LIFE facts were 186 of 2,316
# probeable rows and got ~3 of 12 probes. Which entity types form which
# stratum is ontology content, not code — it lives in strata.yaml beside
# the other two lists (Rule 12). Types not listed land in "other" (visible,
# never silently folded into a stratum).


@lru_cache(maxsize=1)
def strata() -> dict[str, frozenset[str]]:
    """``{stratum: {entity_type, ...}}`` from strata.yaml. Empty is a
    packaging fault: warned, and every fact then reads as "other"."""
    import yaml  # local: the module stays import-light for the pure tests

    path = resolve_pattern_path(_STRATA_FILE)
    data: object = None
    if path is not None:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 — a broken YAML must not crash an eval
            log.warning("recall_eval: %s failed to parse", _STRATA_FILE, exc_info=True)
    out: dict[str, frozenset[str]] = {}
    if isinstance(data, dict):
        for name, types in data.items():
            if isinstance(types, list):
                out[str(name)] = frozenset(str(t).strip().lower() for t in types if t)
    if not out:
        log.warning("recall_eval: %s loaded EMPTY — every fact reads as stratum 'other'", _STRATA_FILE)
    return out


STRATUM_ORDER: tuple[str, ...] = ("life", "knowledge", "system", "other")


def stratum_of(entity_type: str) -> str:
    et = (entity_type or "").strip().lower()
    for name, types in strata().items():
        if et in types:
            return name
    return "other"


RECALLED = "recalled"
PARTIAL = "partial"
MISSED = "missed"
# A probe that never reached the agent (transport/server failure). NEVER a
# memory miss: counting it as one built the first run's 80% headline on a
# false denominator (the server died mid-eval and two dead probes were
# graded "missed" — Rule 20 in this harness's own first outing, 2026-08-21).
PROBE_ERROR = "probe_error"


@dataclass(frozen=True)
class ProbeFact:
    """One graph fact turned into a probe."""

    subject: str            # slug
    subject_name: str       # canonical display name (falls back to slug)
    predicate: str
    obj: str                # object slug or literal text
    authority: str
    t_created: str
    entity_type: str = ""
    stratum: str = "other"


@dataclass
class ProbeResult:
    fact: ProbeFact
    question: str
    answer: str
    score: str              # RECALLED | PARTIAL | MISSED | PROBE_ERROR
    matched_tokens: list[str] = field(default_factory=list)
    expected_tokens: list[str] = field(default_factory=list)
    # LLM-judge annotation, ADVISORY: applied only to the PARTIAL band (the
    # deterministic grader's blind spot is paraphrase), never replacing the
    # deterministic score — both ride in the report so a drifting judge can
    # be caught against a grade that cannot drift.
    judge_verdict: str = ""
    judge_reason: str = ""


def tokens_of(text: str) -> list[str]:
    """Content tokens of a slug/literal: lowercase, split on non-alnum,
    stop-glue removed, 1-char fragments dropped (they match anything)."""
    raw = re.split(r"[^0-9a-zA-ZÀ-ɏ]+", (text or "").lower())
    stop = stop_tokens()
    return [t for t in raw if len(t) > 1 and t not in stop]


def sample_probe_facts(
    rows: list[dict[str, Any]],
    *,
    n: int = 12,
    seed: int | None = None,
    per_stratum: int | None = None,
) -> list[ProbeFact]:
    """Pick up to *n* probeable facts from raw triple rows.

    Eligibility: a concrete object (slug or literal) with at least one
    content token, a predicate that asserts something (weak_predicates()
    skipped), and distinct SUBJECTS — ten facts about one entity would
    measure one retrieval, not ten. Seeded RNG so a quarterly run can be
    reproduced exactly from its recorded seed.
    """
    rng = random.Random(seed)
    weak = weak_predicates()
    eligible: list[ProbeFact] = []
    for r in rows:
        pred = str(r.get("predicate") or "")
        if not pred or pred in weak:
            continue
        obj = str(r.get("object") or r.get("object_literal") or "").strip()
        if not obj or not tokens_of(obj):
            continue
        subject = str(r.get("subject") or "").strip()
        if not subject:
            continue
        etype = str(r.get("entity_type") or "")
        eligible.append(ProbeFact(
            subject=subject,
            subject_name=str(r.get("subject_name") or "").strip() or subject.replace("-", " "),
            predicate=pred,
            obj=obj,
            authority=str(r.get("authority") or ""),
            t_created=str(r.get("t_created") or ""),
            entity_type=etype,
            stratum=stratum_of(etype),
        ))
    rng.shuffle(eligible)
    picked: list[ProbeFact] = []
    seen_subjects: set[str] = set()
    if per_stratum is None:
        for f in eligible:
            if f.subject in seen_subjects:
                continue
            picked.append(f)
            seen_subjects.add(f.subject)
            if len(picked) >= n:
                break
        return picked
    # Equal probes per stratum — a thin stratum (few LIFE facts) yields
    # fewer; the scorecard shows how many each stratum actually got.
    taken: dict[str, int] = {k: 0 for k in STRATUM_ORDER}
    for f in eligible:
        if f.subject in seen_subjects or taken[f.stratum] >= per_stratum:
            continue
        picked.append(f)
        seen_subjects.add(f.subject)
        taken[f.stratum] += 1
    return picked


def build_probe_question(fact: ProbeFact) -> str:
    """An open question about the SUBJECT — never leaking the object.

    (Named ``build_*`` deliberately: it is a pure string former called by
    the dev driver, not a ``probe_*`` loop-pump — the orphan-predicate
    guard claims that prefix for commands something must invoke.)

    Open-ended by design (and language-neutral, Rule 11): a yes/no
    question containing the fact would let the agent parrot it back.
    Retrieval has to surface the fact unprompted for it to count.
    """
    return (
        f"What do you know about {fact.subject_name}? "
        "List the concrete facts you remember."
    )


def score_answer(answer: str, fact: ProbeFact) -> tuple[str, list[str], list[str]]:
    """Deterministic recall score: which of the fact's content tokens
    appear in the answer.

    all → RECALLED · at least half (or ≥2 of many) → PARTIAL · else MISSED.
    Returns (score, matched, expected) so the report can show WHY.
    """
    expected = tokens_of(fact.obj)
    if not expected:
        return MISSED, [], []
    answer_tokens = set(tokens_of(answer))
    matched = [t for t in expected if t in answer_tokens]
    if len(matched) == len(expected):
        return RECALLED, matched, expected
    if len(matched) >= max(1, len(expected) // 2) and len(matched) >= (
        2 if len(expected) >= 4 else 1
    ):
        return PARTIAL, matched, expected
    return MISSED, matched, expected


def judge_prompt(fact: ProbeFact, answer: str) -> str:
    """Grading instruction for the ADVISORY LLM judge on a PARTIAL.

    Told to judge ONLY the text — the judge runs through the agent, which
    has its own memory; "I happen to know this" must not leak into "the
    answer conveyed it". Asks for JSON so parsing is deterministic.
    """
    return (
        "You are grading a memory-recall test. Judge ONLY the ANSWER text "
        "below — do not use anything you yourself know or remember about "
        "the subject. Question: does the ANSWER convey the FACT (possibly "
        "paraphrased, different units, synonyms count)?\n\n"
        f"FACT: {fact.subject_name} — {fact.predicate} — {fact.obj}\n\n"
        f"ANSWER:\n{answer.strip()[:4000]}\n\n"
        'Reply with JSON only: {"verdict": "recalled" | "partial" | "missed", '
        '"reason": "<one sentence>"}'
    )


def parse_judge_verdict(text: str) -> tuple[str, str]:
    """(verdict, reason) from the judge's reply; ("", raw) when unparseable
    so an unusable judge is VISIBLE, never silently a miss."""
    import json as _json

    raw = (text or "").strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        try:
            obj = _json.loads(raw[start : end + 1])
            verdict = str(obj.get("verdict", "")).strip().lower()
            if verdict in {RECALLED, PARTIAL, MISSED}:
                return verdict, str(obj.get("reason", "")).strip()
        except ValueError:
            pass
    return "", raw[:200]


def build_scorecard(results: list[ProbeResult], *, seed: int | None) -> dict[str, Any]:
    """The quarterly scorecard: overall + per-authority rates, raw
    transcripts included so a human can audit every grade (Rule 20 —
    a rate whose denominator you can't inspect is a number, not a truth)."""
    total = len(results)
    counts = {RECALLED: 0, PARTIAL: 0, MISSED: 0, PROBE_ERROR: 0}
    by_authority: dict[str, dict[str, int]] = {}
    by_stratum: dict[str, dict[str, Any]] = {}
    for r in results:
        counts[r.score] += 1
        slot = by_authority.setdefault(
            r.fact.authority or "(none)", {RECALLED: 0, PARTIAL: 0, MISSED: 0, PROBE_ERROR: 0},
        )
        slot[r.score] += 1
        st = by_stratum.setdefault(
            r.fact.stratum or "other",
            {RECALLED: 0, PARTIAL: 0, MISSED: 0, PROBE_ERROR: 0},
        )
        st[r.score] += 1
    for st in by_stratum.values():
        done = st[RECALLED] + st[PARTIAL] + st[MISSED]
        st["completed"] = done
        st["recall_rate"] = round(st[RECALLED] / done, 3) if done else 0.0
    # Rates over COMPLETED probes only — a probe the agent never received
    # says nothing about recall either way. The error count rides beside
    # the rate so the shrunken denominator is visible, never silent.
    completed = total - counts[PROBE_ERROR]
    return {
        "probes": total,
        "completed": completed,
        "probe_errors": counts[PROBE_ERROR],
        "seed": seed,
        "recalled": counts[RECALLED],
        "partial": counts[PARTIAL],
        "missed": counts[MISSED],
        "recall_rate": round(counts[RECALLED] / completed, 3) if completed else 0.0,
        "recall_or_partial_rate": (
            round((counts[RECALLED] + counts[PARTIAL]) / completed, 3) if completed else 0.0
        ),
        "by_authority": by_authority,
        "by_stratum": by_stratum,
        "results": [
            {
                "subject": r.fact.subject,
                "predicate": r.fact.predicate,
                "object": r.fact.obj,
                "authority": r.fact.authority,
                "question": r.question,
                "answer": r.answer,
                "score": r.score,
                "stratum": r.fact.stratum,
                "entity_type": r.fact.entity_type,
                "matched_tokens": r.matched_tokens,
                "expected_tokens": r.expected_tokens,
                "judge_verdict": r.judge_verdict,
                "judge_reason": r.judge_reason,
            }
            for r in results
        ],
    }


def render_markdown(card: dict[str, Any], *, when: str) -> str:
    lines = [
        f"# Memory recall evaluation — {when}",
        "",
        f"Probes: **{card['probes']}** (seed {card['seed']}, "
        f"{card['completed']} completed, {card['probe_errors']} transport errors) · "
        f"recalled **{card['recalled']}** · partial **{card['partial']}** · "
        f"missed **{card['missed']}** · "
        f"recall rate **{card['recall_rate']:.0%}** of completed "
        f"(with partial: {card['recall_or_partial_rate']:.0%})",
        "",
        "## By stratum (the headline that matters is LIFE — the owner's own world)",
        "",
        "| stratum | probes | recalled | partial | missed | recall rate |",
        "|---------|--------|----------|---------|--------|-------------|",
    ]
    for name in STRATUM_ORDER:
        st = card["by_stratum"].get(name)
        if not st:
            continue
        lines.append(
            f"| {name} | {st['completed']} | {st['recalled']} | {st['partial']} "
            f"| {st['missed']} | {st['recall_rate']:.0%} |"
        )
    lines += [
        "",
        "| # | stratum | subject | fact | score | matched | judge |",
        "|---|---------|---------|------|-------|---------|-------|",
    ]
    for i, r in enumerate(card["results"], 1):
        judge = r.get("judge_verdict") or ("" if r["score"] != "partial" else "(no judge)")
        lines.append(
            f"| {i} | {r['stratum']} | {r['subject']} | {r['predicate']}: {r['object'][:50]} "
            f"| {r['score']} | {len(r['matched_tokens'])}/{len(r['expected_tokens'])} | {judge} |"
        )
    lines += [
        "",
        "## Transcripts (for human audit of the deterministic grades)",
        "",
    ]
    for i, r in enumerate(card["results"], 1):
        lines += [
            f"### {i}. {r['subject']} — {r['score']} ({r['stratum']})",
            f"**Fact:** `{r['predicate']}: {r['object']}`",
            f"**Q:** {r['question']}",
        ]
        if r.get("judge_verdict") or r.get("judge_reason"):
            lines.append(
                f"**Judge (advisory):** {r.get('judge_verdict') or 'unparseable'} — "
                f"{r.get('judge_reason', '')}"
            )
        lines += [
            "",
            "> " + (r["answer"] or "(no answer)").replace("\n", "\n> "),
            "",
        ]
    return "\n".join(lines)
