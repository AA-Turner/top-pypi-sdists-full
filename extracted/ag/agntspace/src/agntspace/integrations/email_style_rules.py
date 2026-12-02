"""Style rules from repeated draft edits (A4 of email drafts that learn, Rule 21 + 27).

When the user makes the SAME edit to several of the agent's drafts — always
deleting "I hope this email finds you well.", always opening with "Hi" instead
of "Dear", always cutting the draft to half — that is a preference, not a
one-off. This detector finds those edits in the paired drafts the learning
store keeps and proposes each one as a style rule in /proposals (kind
``email-style-rule``). Approve makes the rule active: ``email_style`` hands it
to the drafter, ahead of the examples. Reject cools it down for
``cooldown_days`` so the same rule is not proposed again meanwhile.

The edits are found line by line and sentence by sentence, without an LLM and
without any word list, so they work in any language. Thresholds and the rule
wording live in ``_meta/email-learning/config/learning.yaml`` (``style_rules``).
"""

from __future__ import annotations

import hashlib
import logging
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

KIND = "email-style-rule"

_TERMINATORS = ".!?。！？"  # arch:deterministic — sentence-end punctuation for tokenization, not a content list


# ── what one edit changed ───────────────────────────────────────────────────


@dataclass(frozen=True)
class Edit:
    """One change the user made to one draft. ``key`` identifies it across drafts."""

    kind: str  # avoid_sentence | add_sentence | greeting | closing | drop_closing | shorter
    key: str
    values: tuple[tuple[str, str], ...] = ()  # template fields, e.g. (("from", "Dear"), ("to", "Hi"))


def _lines(text: str) -> list[str]:
    return [ln.strip() for ln in (text or "").replace("\r\n", "\n").split("\n") if ln.strip()]


def sentences(text: str) -> list[str]:
    """Sentences that END with a terminator. Lines without one (greetings like
    "Hi Anna," and names) are not sentences here, so they never count as a
    removed or added sentence."""
    out: list[str] = []
    for line in _lines(text):
        start = 0
        for i, ch in enumerate(line):
            nxt = line[i + 1] if i + 1 < len(line) else " "
            if ch in _TERMINATORS and (nxt.isspace() or i + 1 == len(line)):
                piece = line[start : i + 1].strip()
                if piece:
                    out.append(piece)
                start = i + 1
    return out


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _first_word(line: str) -> str:
    word = line.split()[0] if line.split() else ""
    return "".join(ch for ch in word if not unicodedata.category(ch).startswith("P"))


def _closing(lines: list[str], *, max_words: int, search: int) -> str:
    """The short line ending with "," near the end ("Kind regards,"). The first
    line is the greeting ("Hi Anna,"), never the closing, even in a two-line reply."""
    for line in reversed(lines[1:][-search:]):
        if line.endswith(",") and 0 < len(line.split()) <= max_words:
            return line
    return ""


def edits_in(draft: str, sent: str, cfg: dict[str, Any]) -> list[Edit]:
    """Every change the user made between the agent's draft and what was sent."""
    lo, hi = int(cfg.get("min_sentence_chars", 12)), int(cfg.get("max_sentence_chars", 240))
    found: list[Edit] = []

    drafted = {_norm(s): s for s in sentences(draft) if lo <= len(s) <= hi}
    kept = {_norm(s): s for s in sentences(sent) if lo <= len(s) <= hi}
    for key, original in drafted.items():
        if key not in kept:
            found.append(Edit("avoid_sentence", key, (("text", original),)))
    for key, original in kept.items():
        if key not in drafted:
            found.append(Edit("add_sentence", key, (("text", original),)))

    d_lines, s_lines = _lines(draft), _lines(sent)
    if d_lines and s_lines:
        g_from, g_to = _first_word(d_lines[0]), _first_word(s_lines[0])
        if g_from and g_to and g_from.casefold() != g_to.casefold():
            found.append(Edit("greeting", f"{g_from.casefold()}>{g_to.casefold()}", (("from", g_from), ("to", g_to))))

    words, search = int(cfg.get("closing_max_words", 4)), int(cfg.get("closing_search_lines", 4))
    c_from = _closing(d_lines, max_words=words, search=search)
    c_to = _closing(s_lines, max_words=words, search=search)
    if c_from and c_to and _norm(c_from) != _norm(c_to):
        found.append(Edit("closing", f"{_norm(c_from)}>{_norm(c_to)}", (("from", c_from.rstrip(",")), ("to", c_to.rstrip(",")))))
    elif c_from and not c_to:
        found.append(Edit("drop_closing", _norm(c_from), (("from", c_from.rstrip(",")),)))

    d_words, s_words = len(draft.split()), len(sent.split())
    if d_words and s_words / d_words <= float(cfg.get("shrink_ratio", 0.6)):
        found.append(Edit("shorter", "shorter"))
    return found


# ── which edits repeat ──────────────────────────────────────────────────────


@dataclass
class Candidate:
    edit: Edit
    draft_ids: list[int] = field(default_factory=list)
    text: str = ""

    @property
    def rule_id(self) -> str:
        return hashlib.sha1(f"{self.edit.kind}|{self.edit.key}".encode()).hexdigest()[:16]


def find_candidates(pairs: Iterable[dict[str, Any]], cfg: dict[str, Any]) -> list[Candidate]:
    """Edits made in at least ``min_pairs`` different drafts, most frequent first."""
    pairs = list(pairs)
    templates = cfg.get("templates") or {}
    seen: dict[tuple[str, str], Candidate] = {}
    for pair in pairs:
        for e in edits_in(pair["body"], pair["sent_body"], cfg):
            c = seen.setdefault((e.kind, e.key), Candidate(e))
            if pair["id"] not in c.draft_ids:
                c.draft_ids.append(pair["id"])

    need = int(cfg.get("min_pairs", 3))
    out: list[Candidate] = []
    for c in seen.values():
        n = len(c.draft_ids)
        if n < need:
            continue
        values = dict(c.edit.values)
        if c.edit.kind == "shorter":
            if not pairs or n / len(pairs) < float(cfg.get("shorter_share", 0.6)):
                continue
            values.update(pct=int(round(float(cfg.get("shrink_ratio", 0.6)) * 100)), n=n, m=len(pairs))
        template = str(templates.get(c.edit.kind) or "")
        if not template:
            continue  # a rule nobody can read is not proposed
        try:
            c.text = template.format(**values)
        except (KeyError, IndexError, ValueError):
            log.warning("email-style-rule: template for %s does not fit its fields", c.edit.kind)
            continue
        out.append(c)
    out.sort(key=lambda c: len(c.draft_ids), reverse=True)
    return out


# ── detector ────────────────────────────────────────────────────────────────


class EmailStyleRuleDetector:
    """Heartbeat-driven: repeated edits → style-rule proposals in /proposals."""

    def __init__(self, vault_dir: Path, learning: Any, *, config: dict[str, Any] | None = None) -> None:
        self._vault_dir = Path(vault_dir)
        self._learning = learning
        self._cfg = dict(config or {})
        self._activity: Any = None

    @property
    def enabled(self) -> bool:
        return bool(self._cfg.get("enabled", True)) and bool(getattr(self._learning, "enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._cfg.get("cadence_hours") or 24)

    async def detect_and_propose(self, *, now: datetime | None = None) -> dict[str, Any]:
        report: dict[str, Any] = {"proposals_written": 0, "skipped_dedup": 0, "candidates": 0}
        if not self.enabled:
            report["disabled"] = True
            return report
        now = now or datetime.now(UTC)
        try:
            pairs = await self._learning.edited_pairs(since=now - timedelta(days=int(self._cfg.get("window_days", 120))))
            candidates = find_candidates(pairs, self._cfg)
            blocked = await self._learning.blocked_rule_ids(now=now)
            pending = {p.proposal_id for p in list_pending(self._vault_dir, KIND)}
        except Exception:  # noqa: BLE001 — a detector never raises into the heartbeat; logged
            log.warning("email-style-rule: detection failed", exc_info=True)
            report["error"] = "detection_failed"
            return report
        report["candidates"] = len(candidates)

        cap = int(self._cfg.get("max_proposals_per_cycle", 3))
        for c in candidates:
            if report["proposals_written"] >= cap:
                break
            if c.rule_id in blocked or stable_proposal_id(KIND, c.rule_id) in pending:
                report["skipped_dedup"] += 1
                continue
            proposal, err = write_proposal(
                self._vault_dir,
                KIND,
                target=c.rule_id,
                title=c.text,
                description=f"You made this edit in {len(c.draft_ids)} drafts the agent wrote.",
                rationale="The same edit in several drafts is a preference; as a rule, the next drafts follow it.",
                examples=[f"draft #{i}" for i in c.draft_ids[:5]],
                payload={"rule_id": c.rule_id, "rule_kind": c.edit.kind, "key": c.edit.key, "text": c.text,
                         "drafts": len(c.draft_ids)},
            )
            if proposal is None:
                log.warning("email-style-rule: proposal not written: %s", err)
                continue
            report["proposals_written"] += 1
            if self._activity is not None:
                try:
                    self._activity.log(
                        category="agent", action="email_style_rule_proposed",
                        summary=f"Proposed an email style rule: {c.text[:100]}",
                        details={"proposal_id": proposal.proposal_id, "rule_id": c.rule_id, "drafts": len(c.draft_ids)},
                        importance="low",
                    )
                except Exception:  # noqa: BLE001 — activity is best effort; the card already exists
                    log.debug("email-style-rule: activity log failed", exc_info=True)
        return report


# ── approve / reject ────────────────────────────────────────────────────────


async def approve_email_style_rule_proposal(vault_dir: Path, proposal_id: str, *, learning: Any) -> tuple[bool, str, dict]:
    """Make the proposed rule active, then consume the card."""
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    if learning is None:
        return False, "learning_not_running", {}
    p = proposal.payload or {}
    rule_id, text = str(p.get("rule_id") or ""), str(p.get("text") or "")
    if not rule_id or not text:
        return False, "proposal_missing_rule", {}
    await learning.decide_rule(rule_id=rule_id, kind=str(p.get("rule_kind") or ""), key=str(p.get("key") or ""),
                               text=text, approved=True)
    reject_proposal(vault_dir, KIND, proposal_id)  # consume on success
    return True, text, {"rule_id": rule_id, "text": text}


async def reject_email_style_rule_proposal(
    vault_dir: Path, proposal_id: str, *, learning: Any, cooldown_days: int,
    now: datetime | None = None,
) -> tuple[bool, str, dict]:
    """Discard the rule and cool it down so it is not proposed again meanwhile.

    ``now`` starts the cooldown; the detector takes the same clock, so a
    caller that passes one to both judges the cooldown on one timeline."""
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    p = proposal.payload or {}
    rule_id = str(p.get("rule_id") or "")
    if learning is not None and rule_id:
        await learning.decide_rule(rule_id=rule_id, kind=str(p.get("rule_kind") or ""), key=str(p.get("key") or ""),
                                   text=str(p.get("text") or ""), approved=False, cooldown_days=cooldown_days, now=now)
    reject_proposal(vault_dir, KIND, proposal_id)
    return True, str(p.get("text") or proposal.title), {"rule_id": rule_id, "cooldown_days": cooldown_days}
