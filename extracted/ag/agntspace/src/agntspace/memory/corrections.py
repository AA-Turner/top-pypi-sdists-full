"""User corrections ledger — semantic tombstones for false memories.

When the user says "that never happened", the correction must survive every
future compaction cycle. Editing MEMORY.md is futile (it's an assembled view,
fully rebuilt by ``_assemble_memory_md``), and editing a summary layer is
doubly futile (recompaction + the journal.db SQL-wins mirror). The durable
mechanism is this append-only ledger at ``memory/corrections.md``:

1. Every correction is ONE line: ``- [user-corrected DATE] NOT TRUE: <claim>``
   with an optional `` | TRUTH: <truth>`` tail and a stable ``(id: c-...)``.
2. ``MemoryEngine._compact_layer`` injects the active entries into every
   compaction context beside the approved-facts seam, with a never-restate
   clause (``corrections_rules`` in memory-consolidate/config/compaction.yaml
   — Rule 12: the prompt text is skill config, the engine constant is only a
   fallback).
3. ``filter_corrected_claims`` is the deterministic post-filter net: any
   output line that restates a corrected claim is stripped before the summary
   is written. The prompt clause is the primary defense; this catches what
   leaks through (same philosophy as ``fabrication_detector``).

The ledger is append-only: retracting a correction appends a
``- [retracted DATE] (id: c-...)`` line instead of deleting — the audit trail
of what the user corrected (and un-corrected) is itself memory ground truth.

Markers ("NOT TRUE:", "TRUTH:", "user-corrected", ids) are stable ASCII
structural identifiers per Rule 11 — the claim/truth payload is any Unicode
in the user's language.
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)

LEDGER_PATH = "memory/corrections.md"

# One correction per line — single-line entries keep parsing deterministic.
_ENTRY_RE = re.compile(
    r"^-\s+\[user-corrected\s+(?P<date>\d{4}-\d{2}-\d{2})\]\s+"
    r"NOT TRUE:\s+(?P<claim>.*?)"
    r"(?:\s+\|\s+TRUTH:\s+(?P<truth>.*?))?"
    r"\s+\(id:\s+(?P<id>c-[0-9a-f-]+)\)\s*$"
)
_RETRACTION_RE = re.compile(
    r"^-\s+\[retracted\s+(?P<date>\d{4}-\d{2}-\d{2})\]\s+\(id:\s+(?P<id>c-[0-9a-f-]+)\)\s*$"
)

# Bullet-cleanup patterns for claims sourced from pending-review bullets:
# leading list markers, [source tags] / [[wiki-link]] brackets, and
# date-bearing parentheticals are formatting, not claim content — keeping
# them poisons token-overlap matching against future restatements.
_LIST_MARKER_RE = re.compile(r"^\s*[-*•]\s+")
_TAG_RE = re.compile(r"\[[^\[\]]*\]")
_WIKILINK_RE = re.compile(r"\[\[([^\[\]]+)\]\]")
_DATE_PAREN_RE = re.compile(r"\(([^()]*\d[^()]*)\)")

_LEDGER_TEMPLATE = """---
title: "Memory Corrections Ledger"
type: memory_corrections
date: "{date}"
author: agent
agent: main
note: "Append-only ledger of user-asserted corrections. Claims listed as NOT TRUE must never be restated as fact in any memory layer. Managed via the correction API/tool — do not edit by hand."
---

# Memory Corrections

Each entry is a claim the user has explicitly marked FALSE. These are
semantic tombstones: every memory compaction reads this list and must
never restate a corrected claim, in any wording.

"""

# Fallback matching thresholds — the YAML `corrections:` block in
# memory-consolidate/config/compaction.yaml is the primary source (Rule 12).
_DEFAULT_MIN_TOKEN_LEN = 4  # arch:deterministic — fallback for skill YAML corrections.min_token_len
_DEFAULT_OVERLAP_THRESHOLD = 0.75  # arch:deterministic — fallback for skill YAML corrections.overlap_threshold

_WORD_RE = re.compile(r"\w+", re.UNICODE)


@dataclass
class CorrectionEntry:
    """One parsed ledger entry."""

    id: str
    date: str
    claim: str
    truth: str = ""
    retracted: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "date": self.date,
            "claim": self.claim,
            "truth": self.truth,
            "retracted": self.retracted,
        }


@dataclass
class CorrectionFilterReport:
    """Result of the deterministic post-filter pass."""

    stripped_lines: list[str] = field(default_factory=list)
    matched_claims: list[str] = field(default_factory=list)
    clean_output: str = ""
    was_modified: bool = False


def _entry_id(claim: str) -> str:
    """Stable id derived from the normalized claim — same claim, same id.

    Deterministic (content-hash, no timestamps/randomness) so re-adding an
    already-corrected claim is idempotent instead of duplicating tombstones.
    """
    normalized = " ".join(claim.casefold().split())
    return f"c-{hashlib.sha1(normalized.encode('utf-8')).hexdigest()[:12]}"


def normalize_claim_from_bullet(bullet: str) -> str:
    """Reduce a pending-review bullet to its claim text.

    Strips the leading list marker, ``[source, tags]``, wiki-link brackets
    (keeping the inner text), and date-bearing parentheticals — those are
    provenance formatting, and their tokens ("observation", "2026") would
    dilute the overlap match against future restatements of the claim.
    """
    text = _LIST_MARKER_RE.sub("", bullet or "")
    text = _WIKILINK_RE.sub(r"\1", text)
    text = _TAG_RE.sub("", text)
    text = _DATE_PAREN_RE.sub("", text)
    return " ".join(text.split())


def _significant_tokens(text: str, min_len: int) -> set[str]:
    """Unicode-aware significant tokens (casefolded, length-filtered).

    ``\\w+`` matches any script (Latin, Cyrillic, CJK runs, Arabic, ...);
    length filtering drops connective short words without a per-language
    stopword list (Rule 11/12 — no hardcoded English word lists).
    """
    return {t.casefold() for t in _WORD_RE.findall(text) if len(t) >= min_len}


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def filter_corrected_claims(
    output: str,
    claims: list[str],
    *,
    min_token_len: int = _DEFAULT_MIN_TOKEN_LEN,
    overlap_threshold: float = _DEFAULT_OVERLAP_THRESHOLD,
) -> CorrectionFilterReport:
    """Strip output lines that restate a user-corrected claim.

    Two deterministic matchers, either strips the line:

    1. Exact containment: the whitespace/case-normalized claim appears as a
       substring of the normalized line (covers short claims and scripts
       where token splitting is coarse, e.g. CJK).
    2. Token overlap: >= ``overlap_threshold`` of the claim's significant
       tokens appear in the line (covers reworded restatements like
       "Completed the ABTB presentation" vs the corrected
       "presentation ABTB was completed").

    This is a safety net, not the primary defense — the never-restate
    clause injected into the compaction prompt is primary. Thresholds come
    from the memory-consolidate skill YAML (``corrections:`` block).
    """
    report = CorrectionFilterReport(clean_output=output)
    if not output or not claims:
        return report

    prepared: list[tuple[str, str, set[str]]] = []
    for claim in claims:
        claim = (claim or "").strip()
        if not claim:
            continue
        prepared.append((claim, _normalize(claim), _significant_tokens(claim, min_token_len)))
    if not prepared:
        return report

    kept: list[str] = []
    for line in output.splitlines():
        stripped = line.strip()
        matched: str | None = None
        if stripped:
            norm_line = _normalize(stripped)
            line_tokens = _significant_tokens(stripped, min_token_len)
            for claim, norm_claim, claim_tokens in prepared:
                if norm_claim and norm_claim in norm_line:
                    matched = claim
                    break
                if claim_tokens:
                    overlap = len(claim_tokens & line_tokens) / len(claim_tokens)
                    if overlap >= overlap_threshold:
                        matched = claim
                        break
        if matched is not None:
            report.stripped_lines.append(stripped)
            if matched not in report.matched_claims:
                report.matched_claims.append(matched)
        else:
            kept.append(line)

    if report.stripped_lines:
        report.clean_output = "\n".join(kept)
        report.was_modified = True
    return report


class CorrectionsLedger:
    """Append-only ledger of user memory corrections at ``memory/corrections.md``."""

    def __init__(self, reader: VaultReader, writer: VaultWriter) -> None:
        self._reader = reader
        self._writer = writer

    # ── read side ────────────────────────────────────────────────

    def _read_raw(self) -> str:
        if not self._reader.exists(LEDGER_PATH):
            return ""
        try:
            return self._reader.read(LEDGER_PATH).content or ""
        except Exception:
            log.debug("corrections ledger read failed", exc_info=True)
            return ""

    def list_entries(self, include_retracted: bool = False) -> list[CorrectionEntry]:
        """Parse all entries, in append order (oldest first)."""
        raw = self._read_raw()
        if not raw:
            return []
        entries: dict[str, CorrectionEntry] = {}
        retracted_ids: set[str] = set()
        for line in raw.splitlines():
            m = _ENTRY_RE.match(line.strip())
            if m:
                entry = CorrectionEntry(
                    id=m.group("id"),
                    date=m.group("date"),
                    claim=m.group("claim").strip(),
                    truth=(m.group("truth") or "").strip(),
                )
                entries[entry.id] = entry
                # Re-adding after a retraction reactivates the correction.
                retracted_ids.discard(entry.id)
                continue
            r = _RETRACTION_RE.match(line.strip())
            if r:
                retracted_ids.add(r.group("id"))
        for eid in retracted_ids:
            if eid in entries:
                entries[eid].retracted = True
        result = list(entries.values())
        if not include_retracted:
            result = [e for e in result if not e.retracted]
        return result

    def active_claims(self) -> list[str]:
        """Claim strings of all active (non-retracted) corrections."""
        return [e.claim for e in self.list_entries()]

    def render_block(self) -> str:
        """Render active entries for injection into compaction context.

        Same line shape as the ledger minus the ids (noise for the LLM).
        Empty string when there are no active corrections — callers skip
        the section entirely.
        """
        lines = []
        for e in self.list_entries():
            tail = f" | TRUTH: {e.truth}" if e.truth else ""
            lines.append(f"- [user-corrected {e.date}] NOT TRUE: {e.claim}{tail}")
        return "\n".join(lines)

    # ── write side ───────────────────────────────────────────────

    def add(
        self,
        claim: str,
        truth: str = "",
        *,
        date: str,
        trust_reason: str = "memory_correction",
    ) -> dict:
        """Append a correction. Idempotent: same normalized claim → same id.

        ``date`` is the correction date (YYYY-MM-DD, caller supplies —
        typically ``local_today()``). Returns the entry dict plus
        ``created: bool`` (False when the claim was already tombstoned).
        """
        claim = " ".join((claim or "").split())
        truth = " ".join((truth or "").split())
        if not claim:
            raise ValueError("correction claim must be non-empty")
        # Single-line entries are the parse contract — pipes would break the
        # TRUTH separator, so normalize them out of the payload.
        claim = claim.replace("|", "/")
        truth = truth.replace("|", "/")

        eid = _entry_id(claim)
        existing = {e.id: e for e in self.list_entries(include_retracted=True)}
        prior = existing.get(eid)
        if prior is not None and not prior.retracted:
            return {**prior.to_dict(), "created": False}

        tail = f" | TRUTH: {truth}" if truth else ""
        line = f"- [user-corrected {date}] NOT TRUE: {claim}{tail} (id: {eid})\n"

        if not self._reader.exists(LEDGER_PATH):
            self._writer.write(
                LEDGER_PATH, _LEDGER_TEMPLATE.format(date=date) + line,
                trust_reason=trust_reason,
            )
        else:
            self._writer.append(LEDGER_PATH, line, trust_reason=trust_reason)
        log.info("Memory correction recorded (%s): NOT TRUE: %s", eid, claim)
        return {
            "id": eid,
            "date": date,
            "claim": claim,
            "truth": truth,
            "retracted": False,
            "created": True,
        }

    def retract(
        self,
        correction_id: str,
        *,
        date: str,
        trust_reason: str = "memory_correction",
    ) -> bool:
        """Retract a correction by id (append-only — adds a retraction line).

        Returns False when the id doesn't exist or is already retracted.
        """
        entries = {e.id: e for e in self.list_entries(include_retracted=True)}
        entry = entries.get(correction_id)
        if entry is None or entry.retracted:
            return False
        line = f"- [retracted {date}] (id: {correction_id})\n"
        self._writer.append(LEDGER_PATH, line, trust_reason=trust_reason)
        log.info("Memory correction retracted (%s)", correction_id)
        return True
