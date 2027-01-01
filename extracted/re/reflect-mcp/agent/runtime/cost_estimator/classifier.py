# @scry.bind impl~ce010002 design.cost-estimator-api~fdf6a34e#3a
"""Scope-text → categorical-label classifier (anonymization 3a).

Per design §3a, the raw ``scope_text`` from a deliverable's
summary must not flow into the corpus verbatim. The label
classifier replaces it with one of a fixed taxonomy of
categories. The corpus then carries the categorical signal
without the business-context PII.

Phase 1 implementation: keyword + regex matching. No LLM.

The taxonomy is the same one design §3a names, in stable
order. Adding a category is a code change; downgrading a
category is a corpus-rewriting operation owned by a future
migration script.

Why no LLM for Phase 1:
  - The classifier runs at close-out time, which is in the hot
    path of the deliverable primitive. An LLM call here doubles
    the latency budget on every close.
  - Phase 1 is internal-only; the only consumer is reflection's
    own substrate. Keyword classification is good enough at this
    scale.
  - Once a customer is paying for an estimate, we can swap to a
    small classifier (Haiku or a dedicated lightweight model)
    without changing the corpus schema — ``scope_label`` is the
    output column either way.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


# Stable order. Categories are extended by appending; positions
# are stable for tests and analytics queries that rely on the
# string value.
SCOPE_TAXONOMY: tuple[str, ...] = (
    "data-pipeline build",
    "investigative dossier",
    "single-file edit / patch",
    "multi-track feature spec",
    "deploy / infrastructure change",
    "research + synthesis",
    "report / analysis",
    "ui / frontend build",
    "agent / runtime primitive",
    "other",
)


# Keyword set per category. Patterns are intentionally broad
# substring matches — false positives are recoverable (they
# weight the right neighborhood of analogs); false negatives
# fall through to ``'other'`` which is a safe-but-low-signal
# bucket.
#
# Order matters: the classifier walks this in declaration order
# and returns the first match. Put narrower categories first.
_KEYWORD_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "deploy / infrastructure change",
        (
            "deploy", "rollout", "cloudflare", "d1", "wrangler",
            "cron", "dns", "infra", "infrastructure", "kubernetes",
            "docker", "release", "publish", "pypi",
        ),
    ),
    (
        "agent / runtime primitive",
        (
            "deliverable primitive", "wake loop", "scry marker",
            "runtime", "primitive", "substrate", "dispatcher",
            "wake hook", "ledger", "cost aggregator", "aggregator",
            "estimator",
        ),
    ),
    (
        "ui / frontend build",
        (
            "react", "tsx", "component", "frontend", "page",
            "landing", "css", "tailwind", "ui", "button", "form",
            "modal",
        ),
    ),
    (
        "data-pipeline build",
        (
            "etl", "data pipeline", "warehouse", "ingest",
            "transform", "load", "pipeline", "stream", "kafka",
            "queue",
        ),
    ),
    (
        "investigative dossier",
        (
            "dossier", "investigation", "investigate", "report on",
            "research dossier", "case file", "profile of",
        ),
    ),
    (
        "multi-track feature spec",
        (
            "spec", "feature spec", "multi-track", "cross-track",
            "milestone", "design doc",
        ),
    ),
    (
        "research + synthesis",
        (
            "research", "synthesize", "synthesis", "literature",
            "compare", "comparison", "survey",
        ),
    ),
    (
        "report / analysis",
        (
            "analysis", "analyze", "report", "summary", "write-up",
            "writeup", "audit",
        ),
    ),
    (
        "single-file edit / patch",
        (
            "patch", "edit", "fix", "tweak", "rename", "refactor",
            "one-liner", "single file",
        ),
    ),
)


# Pre-compile case-insensitive regex over each keyword set. The
# pattern matches any of the keywords as substrings, since the
# scope texts the substrate produces are short paragraphs.
def _compile_pattern(words: tuple[str, ...]) -> re.Pattern[str]:
    # Escape and join; word-bounded only on terms without spaces.
    parts: list[str] = []
    for w in words:
        escaped = re.escape(w)
        if " " in w:
            parts.append(escaped)
        else:
            parts.append(rf"\b{escaped}\b")
    return re.compile("|".join(parts), re.IGNORECASE)


_COMPILED_RULES: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (label, _compile_pattern(words))
    for (label, words) in _KEYWORD_RULES
)


@dataclass(frozen=True)
class ClassifyResult:
    """Output of ``classify_scope``.

    ``label`` is the chosen taxonomy entry (always one of
    ``SCOPE_TAXONOMY``). ``confidence`` is a 0.0–1.0 hint based
    on number of distinct keyword hits; 0 indicates the 'other'
    fallback was triggered.
    """

    label: str
    confidence: float
    matched_terms: tuple[str, ...]


def classify_scope(scope_text: Optional[str]) -> ClassifyResult:
    """Classify a scope-text string into a SCOPE_TAXONOMY label.

    Returns ``'other'`` with confidence 0.0 when no rule matches
    or when input is empty / None — i.e. always returns a row;
    never raises.
    """
    if not scope_text:
        return ClassifyResult(label="other", confidence=0.0, matched_terms=())

    best_label: Optional[str] = None
    best_matches: list[str] = []
    for label, pattern in _COMPILED_RULES:
        matches = pattern.findall(scope_text)
        if matches:
            best_label = label
            best_matches = [m.lower() for m in matches]
            break  # declaration order = priority; first match wins.

    if best_label is None:
        return ClassifyResult(label="other", confidence=0.0, matched_terms=())

    # Confidence: count of distinct matches, capped at 5 → 0.0-1.0.
    distinct = sorted(set(best_matches))
    confidence = min(1.0, len(distinct) / 5.0)
    return ClassifyResult(
        label=best_label,
        confidence=confidence,
        matched_terms=tuple(distinct),
    )


__all__ = [
    "ClassifyResult",
    "SCOPE_TAXONOMY",
    "classify_scope",
]
