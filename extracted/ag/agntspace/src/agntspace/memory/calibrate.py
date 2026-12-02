"""/calibrate (ARMS plan, Phase 5): one correction, three places.

1. **Memory**: the correction lands in the append-only corrections ledger
   through ``record_correction``, the same path as *Mark false* and the
   ``correct_memory`` tool (no layer restates it, ``MEMORY.md`` loses the
   matching lines now, the rebuild is queued).
2. **The memories that said it**: memory files sharing the wrong claim's key
   words, from the search index (``VaultSearch.search_any``).
3. **The skill**: a fix parked on the skill's ``/note`` backlog — the skill
   named, or the closest by meaning above a threshold.

Each calibration is a row in the ``calibrations`` table with its links. All
wording and thresholds: ``_meta/calibrate/config/calibrate.yaml``.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

log = logging.getLogger(__name__)

SKILL = "calibrate"
CONFIG_FILE = "calibrate.yaml"


class CalibrationError(RuntimeError):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def load_config(skill_loader: Any) -> dict[str, Any]:
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:
        return {}
    return cfg if isinstance(cfg, dict) else {}


# -- the shared correction path ---------------------------------------------------

async def record_correction(engine: Any, work_queue: Any, claim: str, truth: str) -> dict[str, Any]:
    """Ledger entry + strike from MEMORY.md + the rebuild, as one call.

    ``{entry, struck, cascade_job_id}``. The rebuild job's payload is constant
    so a burst of corrections coalesces into one rebuild. Raises ValueError
    for an empty claim (from the ledger)."""
    from agntspace.infra.timezone import local_today

    entry = await asyncio.to_thread(engine.corrections.add, claim, truth, date=local_today())
    struck = await asyncio.to_thread(engine.strike_corrected_from_memory_md, [entry["claim"]])
    job_id = None
    if work_queue is not None:
        try:
            job_id = await work_queue.enqueue("memory_correction_cascade", {"reason": "user_correction"})
        except Exception:
            log.warning("Correction cascade enqueue failed", exc_info=True)
    return {"entry": entry, "struck": struck, "cascade_job_id": job_id}


# -- the command ------------------------------------------------------------------

@dataclass(frozen=True)
class CalibrateCommand:
    claim: str
    truth: str
    skill: str  # "" when no skill was named


def parse_calibrate_command(text: str, cfg: dict[str, Any], skill_names: dict[str, str]) -> CalibrateCommand | None:
    """``/calibrate [skill:] <wrong> [=> <true>]``; None for anything else.

    A leading skill name or title (longest first) followed by ``:`` picks the
    skill; the colon is required so a claim that merely starts with a word
    like "invoice" is not read as a skill."""
    command = cfg.get("command") if isinstance(cfg.get("command"), dict) else {}
    word = str(command.get("word") or "").strip()
    if not word:
        return None
    m = re.match(rf"^\s*/{re.escape(word)}(?:\s+(.*))?\s*$", text or "", flags=re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    rest = (m.group(1) or "").strip()
    skill = ""
    low = rest.lower()
    for key in sorted(skill_names, key=len, reverse=True):
        if low.startswith(key + ":"):
            skill = skill_names[key]
            rest = rest[len(key) + 1:].strip()
            break
    claim, truth = rest, ""
    for sep in command.get("separators") or []:
        if sep and sep in rest:
            claim, truth = (part.strip() for part in rest.split(sep, 1))
            break
    return CalibrateCommand(claim=claim, truth=truth, skill=skill)


def key_words(text: str, cfg: dict[str, Any]) -> list[str]:
    """The words of a claim to find it by, in any Unicode script: long enough
    words, plus numbers and all-capital abbreviations of any length when the
    config keeps them."""
    n = int(cfg.get("min_word_length", 4))
    numbers, abbreviations = bool(cfg.get("keep_numbers", True)), bool(cfg.get("keep_abbreviations", True))

    def keep(w: str) -> bool:
        if len(w) >= n:
            return True
        if numbers and w.isdigit():
            return True
        return abbreviations and len(w) > 1 and w.isupper()

    return list(dict.fromkeys(w for w in re.findall(r"\w+", text or "", flags=re.UNICODE) if keep(w)))


def note_text(cfg: dict[str, Any], claim: str, truth: str) -> str:
    truth_part = str(cfg.get("truth_part") or "").replace("{truth}", truth) if truth else ""
    return str(cfg.get("note_template") or "").replace("{claim}", claim).replace("{truth_part}", truth_part)


def reply(cfg: dict[str, Any], key: str, **values: Any) -> str:
    replies = (cfg.get("command") or {}).get("replies") or {}
    text = str(replies.get(key) or "")
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def render_done(cfg: dict[str, Any], result: dict[str, Any]) -> str:
    truth = result["truth"]
    links = result["linked_memories"]
    memories = reply(cfg, "memories_note", count=len(links)) if links else reply(cfg, "no_memories")
    skill = (
        reply(cfg, "skill_note", skill=result["skill"], open=result.get("open_notes", 1))
        if result.get("skill") else reply(cfg, "no_skill")
    )
    return reply(
        cfg, "done", claim=result["claim"],
        truth_note=reply(cfg, "truth_note", truth=truth) if truth else "",
        memories_note=memories, skill_note=skill,
    ).strip()


# -- the store ----------------------------------------------------------------------

class CalibrationStore:
    """The ``calibrations`` table (agntspace.db): one row per calibration."""

    def __init__(self, db: Any) -> None:
        self._db = db
        self._ready = False

    async def ensure_schema(self) -> None:
        if self._ready:
            return
        await self._db.execute(
            "CREATE TABLE IF NOT EXISTS calibrations ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  correction_id TEXT NOT NULL,"
            "  claim TEXT NOT NULL,"
            "  truth TEXT NOT NULL DEFAULT '',"
            "  skill TEXT NOT NULL DEFAULT '',"
            "  skill_match TEXT NOT NULL DEFAULT '',"
            "  note_id INTEGER,"
            "  linked_memories TEXT NOT NULL DEFAULT '[]',"
            "  conversation_id TEXT NOT NULL DEFAULT '',"
            "  created_at TEXT NOT NULL"
            ")"
        )
        await self._db.execute("CREATE INDEX IF NOT EXISTS idx_calibrations_correction ON calibrations(correction_id)")
        await self._db.commit()
        self._ready = True

    async def add(self, row: dict[str, Any]) -> int:
        await self.ensure_schema()
        cur = await self._db.execute(
            "INSERT INTO calibrations (correction_id, claim, truth, skill, skill_match, note_id, linked_memories, "
            "conversation_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row["correction_id"], row["claim"], row["truth"], row.get("skill", ""), row.get("skill_match", ""),
             row.get("note_id"), json.dumps(row.get("linked_memories") or [], ensure_ascii=False),
             row.get("conversation_id", ""), datetime.now(UTC).isoformat()),
        )
        await self._db.commit()
        return int(cur.lastrowid)

    async def by_correction(self) -> dict[str, dict[str, Any]]:
        """The newest calibration per correction id: what the corrections list shows."""
        await self.ensure_schema()
        cur = await self._db.execute(
            "SELECT id, correction_id, skill, skill_match, note_id, linked_memories, created_at "
            "FROM calibrations ORDER BY id ASC"
        )
        out: dict[str, dict[str, Any]] = {}
        for cid, corr, skill, match, note_id, links, created in await cur.fetchall():
            out[corr] = {"id": cid, "skill": skill, "skill_match": match, "note_id": note_id,
                         "linked_memories": json.loads(links or "[]"), "created_at": created}
        return out


# -- the action -------------------------------------------------------------------------

async def calibrate(
    *,
    cfg: dict[str, Any],
    engine: Any,
    work_queue: Any,
    search: Any,
    skills: Any,
    notes: Any,
    store: CalibrationStore,
    claim: str,
    truth: str = "",
    skill: str = "",
    conversation_id: str = "",
) -> dict[str, Any]:
    """Record the correction, link the memories that say it, note the fix on the skill.

    Raises ``CalibrationError`` when the claim is empty or memory is not wired.
    The links and the skill note are best effort: either can come back empty,
    and the result says so."""
    claim, truth = " ".join((claim or "").split()), " ".join((truth or "").split())
    if not claim:
        raise CalibrationError("say what was wrong")
    if engine is None:
        raise CalibrationError("memory is not available")
    recorded = await record_correction(engine, work_queue, claim, truth)
    entry = recorded["entry"]

    links: list[dict[str, Any]] = []
    if search is not None and hasattr(search, "search_any"):
        try:
            hits = await search.search_any(
                key_words(claim, cfg), area=str(cfg.get("memory_area", "memory")),
                limit=int(cfg.get("max_linked_memories", 5)),
            )
            links = [{"path": h["path"], "title": h.get("title") or "", "snippet": h.get("snippet") or ""} for h in hits]
        except Exception:
            log.debug("calibrate: related memories unavailable", exc_info=True)

    skill_name, match = "", ""
    if skill and skills is not None and skills.get_skill(skill) is not None:
        skill_name, match = skill, "named"
    elif skills is not None and hasattr(skills, "find_matching_skills"):
        try:
            hits = skills.find_matching_skills(
                task_text=f"{claim} {truth}".strip(), top_k=1, min_score=float(cfg.get("skill_min_score", 0.45)),
            )
        except Exception:
            hits = []
        if hits:
            skill_name, match = hits[0][0], f"similar:{float(hits[0][1]):.2f}"

    note_id = None
    open_notes = 0
    if skill_name and notes is not None:
        note = await notes.add(skill_name, note_text(cfg, claim, truth), source="calibration",
                               conversation_id=conversation_id)
        note_id = note["id"]
        open_notes = len(await notes.list(skill_name, statuses=("open",)))

    row_id = await store.add({
        "correction_id": entry["id"], "claim": entry["claim"], "truth": entry["truth"], "skill": skill_name,
        "skill_match": match, "note_id": note_id, "linked_memories": links, "conversation_id": conversation_id,
    })
    return {
        "id": row_id,
        "correction_id": entry["id"],
        "claim": entry["claim"],
        "truth": entry["truth"],
        "created": entry["created"],
        "memory_md_lines_struck": recorded["struck"],
        "cascade_job_id": recorded["cascade_job_id"],
        "linked_memories": links,
        "skill": skill_name,
        "skill_match": match,
        "note_id": note_id,
        "open_notes": open_notes,
    }
