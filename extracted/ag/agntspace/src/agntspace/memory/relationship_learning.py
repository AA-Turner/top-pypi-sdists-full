"""The user rewriting an agent-written insight, read back (Rule 27).

RELATIONSHIP.md is the agent's understanding of the user, and the weekly
evolution pass writes into it. When the user REWRITES one of those insights
they are doing the most direct thing anyone can do to correct a model of
themselves — and until now that rewrite went to a ``user_override`` activity
event and nowhere else. The next evolution ran the same prompt against the
same history and could produce the same rejected sentence forever.

Three actions on the edit surface, and only two of them are corrections:

* ``replace`` — a rewrite. The (ours -> theirs) pair is the strongest
  possible evidence of how they want to be described.
* ``remove``  — a rejection. Rule 27c: the negative answer has to be
  representable, or "stop saying this about me" is unsayable and only
  "say this differently" survives.
* ``add``     — a FILL. They wrote something we never proposed, so there is
  nothing we got wrong. Capturing it would fill the corpus with examples of
  nothing (the same distinction that separates ``user`` from
  ``user_override`` in finance and in the conversation titler).

Same discipline as ``finance/hint_learning.py`` and ``finance/exemplar_store.py``,
deliberately — a fourth bespoke shape would be a fourth thing to maintain:

- **Pure functions + explicit Paths.** No engine/DB coupling, so it unit-tests
  without the daily-cycle stack. The caller resolves the dir from VaultPaths.
- **Bounded.** A style corpus, not an audit log: the newest rewrites say more
  about how the user wants to be described today than last quarter's do.
- **Never raises.** A broken learning loop must never break editing your own
  relationship file.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

__all__ = [
    "learned_guidance",
    "record_document_correction",
    "record_evolution_decision",
    "record_insight_correction",
    "resolve_config",
]

_STORE = "insight-corrections.jsonl"

# Conservative fallbacks, used only when the skill YAML is unreadable: fewer
# injected examples rather than more, because this text lands in a prompt that
# rewrites the agent's model of a person.
_FALLBACK: dict[str, Any] = {  # arch:deterministic — degrade path when the skill YAML is unreadable; the live values are relationship-evolution/config/insight-learning.yaml
    "enabled": True,
    "max_examples": 6,
    "max_chars": 900,
    "keep": 40,
    "header": (
        "The user has corrected insights you previously wrote about them. "
        "Treat these as binding: match the phrasing they chose, and do not "
        "re-state anything they removed."
    ),
}

# The two edit actions that mean "you were wrong". ``add`` is excluded by
# design — see the module docstring.
_CORRECTING_ACTIONS = frozenset({"replace", "remove"})


def _append(store_dir: Path, row: dict, keep: int) -> bool:
    """Append one bounded row. Learning is fail-soft on every edit path."""
    try:
        store_dir.mkdir(parents=True, exist_ok=True)
        path = store_dir / _STORE
        lines = []
        if path.exists():
            lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        lines.append(json.dumps(row, ensure_ascii=False))
        path.write_text(
            "\n".join(lines[-max(1, int(keep)):]) + "\n",
            encoding="utf-8",
        )
        return True
    except Exception:
        log.debug("relationship correction not recorded", exc_info=True)
        return False


def _meaningful_lines(content: str) -> list[str]:
    """Comparable relationship facts, excluding formatting and frontmatter."""
    lines: list[str] = []
    in_frontmatter = False
    for raw in (content or "").splitlines():
        line = raw.strip()
        if line == "---":
            in_frontmatter = not in_frontmatter
            continue
        if in_frontmatter or not line or line.startswith("#"):
            continue
        lines.append(line.removeprefix("- ").strip())
    return lines


def _changed_pairs(before: str, after: str) -> list[tuple[str, str]]:
    """Return human-edited replacements/removals; insertions are fills."""
    old = _meaningful_lines(before)
    new = _meaningful_lines(after)
    pairs: list[tuple[str, str]] = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(a=old, b=new).get_opcodes():
        if tag not in {"replace", "delete"}:
            continue
        old_text = " | ".join(old[i1:i2])[:600]
        new_text = " | ".join(new[j1:j2])[:600] if tag == "replace" else ""
        if old_text and old_text != new_text:
            pairs.append((old_text, new_text))
    return pairs


def _proposal_changes(current: str, proposed: str) -> list[str]:
    """Compact the proposal to only facts it added or changed."""
    old = _meaningful_lines(current)
    new = _meaningful_lines(proposed)
    changes: list[str] = []
    for tag, _i1, _i2, j1, j2 in SequenceMatcher(a=old, b=new).get_opcodes():
        if tag in {"replace", "insert"}:
            changes.extend(x[:240] for x in new[j1:j2] if x)
    return changes[:8]


def resolve_config(skills: Any) -> dict:
    """Merge the relationship-evolution skill's ``insight_learning`` block
    over the fallbacks. An unreadable skill degrades to working defaults
    rather than to an exception inside a route handler."""
    cfg = dict(_FALLBACK)
    if skills is None:
        return cfg
    try:
        raw = skills.load_skill_config_file(
            "relationship-evolution", "insight-learning.yaml",
        )
    except Exception:
        log.debug("relationship insight-learning config unavailable", exc_info=True)
        return cfg
    block = raw.get("insight_learning") if isinstance(raw, dict) else None
    if isinstance(block, dict):
        cfg.update({k: v for k, v in block.items() if v is not None})
    return cfg


def record_insight_correction(
    store_dir: Path,
    *,
    action: str,
    insight: str,
    replacement: str = "",
    keep: int = 40,
) -> bool:
    """Append one correction. True when something was recorded.

    Returns False — not an error — for ``add``: a fill is a legitimate edit
    that simply teaches nothing about what we got wrong.
    """
    act = (action or "").strip().lower()
    before = (insight or "").strip()
    after = (replacement or "").strip()
    if act not in _CORRECTING_ACTIONS or not before:
        return False
    if act == "replace" and (not after or after == before):
        # A "rewrite" that changed nothing is not evidence of anything.
        return False
    try:
        row = {
            "action": act,
            "before": before,
            "after": after,
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        return _append(store_dir, row, keep)
    except Exception:
        log.debug("relationship insight correction not recorded", exc_info=True)
        return False


def record_document_correction(
    store_dir: Path, *, before: str, after: str, keep: int = 40,
) -> int:
    """Capture replacements/removals from a full RELATIONSHIP.md edit."""
    count = 0
    for old, new in _changed_pairs(before, after):
        if record_insight_correction(
            store_dir,
            action="replace" if new else "remove",
            insight=old,
            replacement=new,
            keep=keep,
        ):
            count += 1
    return count


def record_evolution_decision(
    store_dir: Path,
    *,
    decision: str,
    current: str,
    proposed: str,
    accepted: str = "",
    reason: str = "",
    keep: int = 40,
) -> bool:
    """Remember accepted/rejected weekly proposals for the next proposal."""
    verdict = (decision or "").strip().lower()
    if verdict not in {"approved", "rejected"} or not proposed.strip():
        return False
    final = accepted if accepted.strip() else proposed
    row = {
        "action": f"evolution_{verdict}",
        "changes": _proposal_changes(current, final if verdict == "approved" else proposed),
        "reason": (reason or "").strip()[:300],
        "proposal_hash": hashlib.sha256(proposed.strip().encode("utf-8")).hexdigest(),
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    # An edited approval is itself a correction of the proposal. Preserve its
    # exact before/after facts as well as the positive decision record.
    if verdict == "approved" and accepted.strip() and accepted.strip() != proposed.strip():
        record_document_correction(store_dir, before=proposed, after=accepted, keep=keep)
    return _append(store_dir, row, keep)


def _load(store_dir: Path, limit: int) -> list[dict]:
    """Newest first. Never raises — a corrupt line is skipped, not fatal."""
    path = store_dir / _STORE
    if limit <= 0 or not path.exists():
        return []
    rows: list[dict] = []
    try:
        for line in reversed(path.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            if isinstance(row, dict) and (
                row.get("before") or str(row.get("action", "")).startswith("evolution_")
            ):
                rows.append(row)
            if len(rows) >= limit:
                break
    except Exception:
        log.debug("relationship insight corrections unreadable", exc_info=True)
    return rows


def learned_guidance(store_dir: Path, cfg: dict | None = None) -> str:
    """The injectable block for the evolution prompt. "" when nothing to say.

    Empty on a fresh vault is the load-bearing case: the evolution prompt must
    be byte-identical to before until the user has actually corrected
    something, so this can never be blamed for a change it did not cause.
    """
    conf = {**_FALLBACK, **(cfg or {})}
    if not conf.get("enabled", True):
        return ""
    rows = _load(store_dir, int(conf.get("max_examples", 6)))
    if not rows:
        return ""
    budget = int(conf.get("max_chars", 900))
    lines: list[str] = []
    for row in rows:
        action = row.get("action")
        if action == "remove":
            entry = f'- REMOVED by the user, do not write it again: "{row["before"]}"'
        elif action == "replace":
            entry = f'- You wrote: "{row["before"]}" -> they rewrote it as: "{row["after"]}"'
        elif action == "evolution_rejected":
            changes = "; ".join(row.get("changes") or []) or "the proposal as a whole"
            reason = f' Reason: {row.get("reason")}' if row.get("reason") else ""
            entry = f'- REJECTED evolution, do not propose unchanged: {changes}.{reason}'
        elif action == "evolution_approved":
            changes = "; ".join(row.get("changes") or []) or "the proposal as a whole"
            entry = f"- APPROVED evolution precedent: {changes}"
        else:
            continue
        if sum(len(x) + 1 for x in lines) + len(entry) > budget:
            break
        lines.append(entry)
    if not lines:
        return ""
    return str(conf.get("header", _FALLBACK["header"])).strip() + "\n" + "\n".join(lines)
