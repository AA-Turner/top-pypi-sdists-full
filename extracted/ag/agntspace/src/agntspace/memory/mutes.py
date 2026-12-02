"""User memory mutes — ambient-recall suppression without deletion (E7 tail).

A muted topic is dropped from the per-turn ``# Relevant Memories`` injection
pool ONLY. The facts stay in the graph, stay queryable through explicit tools
(``query_knowledge`` / ``query_memory_graph`` never mute — the user asked),
and nothing is retracted. This is the third verb in the forgetting family:

    correct_memory      — a remembered PROSE fact is wrong (corrections ledger)
    forget_memory       — retract graph facts (tombstone, no auto re-learn)
    mute_memory_topic   — stop bringing a topic up ambiently (this module)

The mute list is USER DATA, so it lives at the sync-surviving vault override
path (``agntspace/system/memory-mutes.yaml`` — the entity-identity /
eval-cases convention), never in the vendor-synced skills tree.

File shape::

    mutes:
      - topic: "bauhaus renovation"
        reason: "painful project, stop mentioning it"
        created: "2026-07-20T12:00:00+00:00"

Matching is word-boundary-aware on lowercased candidate text (title, graph
subject/object, path), so muting "art" never suppresses "start". All loaders
fail open — a corrupt file mutes nothing.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_VAULT_OVERRIDE_REL = "agntspace/system/memory-mutes.yaml"

# (mtime, path) → lowercased topic list; single-entry cache per process.
_cache: dict[str, tuple[float, list[str]]] = {}


def _mutes_path(vault_root: str | Path) -> Path:
    return Path(vault_root) / _VAULT_OVERRIDE_REL


def _read_raw(path: Path) -> dict[str, Any]:
    try:
        import yaml

        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception:  # noqa: BLE001 — corrupt mute file mutes nothing
        log.debug("memory-mutes load failed", exc_info=True)
        return {}


def _entries(raw: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for e in raw.get("mutes") or []:
        if isinstance(e, dict) and str(e.get("topic", "")).strip():
            out.append(e)
        elif isinstance(e, str) and e.strip():
            out.append({"topic": e.strip()})
    return out


def load_memory_mutes(vault_root: str | Path | None) -> list[str]:
    """Lowercased muted topics; mtime-cached; [] on any failure."""
    if not vault_root:
        return []
    path = _mutes_path(vault_root)
    key = str(path)
    try:
        mtime = path.stat().st_mtime
    except OSError:
        _cache.pop(key, None)
        return []
    cached = _cache.get(key)
    if cached and cached[0] == mtime:
        return cached[1]
    topics = [
        str(e["topic"]).strip().lower()
        for e in _entries(_read_raw(path))
    ]
    topics = [t for t in topics if t]
    _cache[key] = (mtime, topics)
    return topics


def list_memory_mutes(vault_root: str | Path) -> list[dict[str, Any]]:
    return _entries(_read_raw(_mutes_path(vault_root)))


def _write(path: Path, entries: list[dict[str, Any]]) -> None:
    import yaml

    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"mutes": entries}
    path.write_text(
        "# Memory mutes — topics suppressed from ambient recall (agent-managed,\n"
        "# user-owned; survives upgrades). Managed via the mute_memory_topic tool.\n"
        + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    _cache.pop(str(path), None)


def add_memory_mute(
    vault_root: str | Path, topic: str, *, reason: str = "",
) -> dict[str, Any]:
    """Add a mute; idempotent on the lowercased topic. Returns the entry."""
    topic_clean = (topic or "").strip()
    if not topic_clean:
        raise ValueError("topic is required")
    path = _mutes_path(vault_root)
    entries = _entries(_read_raw(path))
    for e in entries:
        if str(e["topic"]).strip().lower() == topic_clean.lower():
            return e
    entry: dict[str, Any] = {
        "topic": topic_clean,
        "reason": reason or "",
        "created": datetime.now(UTC).isoformat(),
    }
    entries.append(entry)
    _write(path, entries)
    return entry


def remove_memory_mute(vault_root: str | Path, topic: str) -> bool:
    """Remove a mute by topic (case-insensitive). True when removed."""
    topic_clean = (topic or "").strip().lower()
    if not topic_clean:
        return False
    path = _mutes_path(vault_root)
    entries = _entries(_read_raw(path))
    kept = [e for e in entries if str(e["topic"]).strip().lower() != topic_clean]
    if len(kept) == len(entries):
        return False
    _write(path, kept)
    return True


def is_muted_text(text: str, topics: list[str]) -> bool:
    """Word-boundary-aware topic match on lowercased *text*.

    Hyphens/underscores count as boundaries so slug segments match
    ("bauhaus" mutes "bauhaus-renovation") while substrings inside words
    do not ("art" never mutes "start").
    """
    if not topics or not text:
        return False
    hay = text.lower()
    for topic in topics:
        if not topic:
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(topic) + r"(?![a-z0-9])"
        if re.search(pattern, hay):
            return True
    return False
