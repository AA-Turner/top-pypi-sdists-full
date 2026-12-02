"""Per-skill fix backlog and batched revisions (ARMS plan, Phase 5: ``/note``).

A note is a fix someone wants in a skill ("ask for the invoice date before the
amount"). Notes park on the skill's backlog instead of interrupting the work
in front of you; **Apply all** turns the open notes into one drafted revision
of the skill's ``SKILL.md``, filed as a ``skill_revision`` proposal. Approving
it writes the skill; rejecting it returns the notes to the backlog.

Storage: the ``skill_notes`` table (agntspace.db). Pending revisions:
``system/skill-revisions/<skill>/SKILL.md`` plus ``revision.json``, outside the
skills tree so the loader never runs an unapproved skill. Prompt, limits and
reply wording: ``_meta/skill-notes/config/notes.yaml``.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from agntspace.llm.base import Message

log = logging.getLogger(__name__)

SKILL = "skill-notes"
CONFIG_FILE = "notes.yaml"
REVISIONS_DIR = "system/skill-revisions"
_CUT_OFF = {"length", "max_tokens"}  # arch:deterministic — provider stop-reason identifiers


class RevisionError(RuntimeError):
    """A revision could not be drafted or applied. ``reason`` is a sentence."""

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


def content_hash(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


# -- the store ------------------------------------------------------------------

class SkillNotesStore:
    """The ``skill_notes`` table. ``status``: open, proposed (in a pending
    revision), applied, dismissed."""

    def __init__(self, db: Any) -> None:
        self._db = db
        self._ready = False

    async def ensure_schema(self) -> None:
        if self._ready:
            return
        await self._db.execute(
            "CREATE TABLE IF NOT EXISTS skill_notes ("
            "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "  skill TEXT NOT NULL,"
            "  note TEXT NOT NULL,"
            "  source TEXT NOT NULL DEFAULT 'user',"
            "  conversation_id TEXT NOT NULL DEFAULT '',"
            "  status TEXT NOT NULL DEFAULT 'open',"
            "  created_at TEXT NOT NULL,"
            "  updated_at TEXT NOT NULL"
            ")"
        )
        await self._db.execute(
            "CREATE INDEX IF NOT EXISTS idx_skill_notes_skill ON skill_notes(skill, status)"
        )
        await self._db.commit()
        self._ready = True

    @staticmethod
    def _row(r: Any) -> dict[str, Any]:
        keys = ("id", "skill", "note", "source", "conversation_id", "status", "created_at", "updated_at")
        return dict(zip(keys, r, strict=True))

    async def add(self, skill: str, note: str, *, source: str = "user", conversation_id: str = "") -> dict[str, Any]:
        await self.ensure_schema()
        now = datetime.now(UTC).isoformat()
        cur = await self._db.execute(
            "INSERT INTO skill_notes (skill, note, source, conversation_id, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'open', ?, ?)",
            (skill, note.strip(), source, conversation_id or "", now, now),
        )
        await self._db.commit()
        return (await self.get(int(cur.lastrowid)))  # type: ignore[return-value]

    async def add_once(
        self,
        skill: str,
        note: str,
        *,
        source: str,
        conversation_id: str,
    ) -> dict[str, Any]:
        """Add an externally sourced note idempotently.

        ``conversation_id`` is the stable source reference (for example an
        action-plan item id).  A drafting failure leaves the note open, so a
        retry must reuse it rather than teach the same finding twice.
        """
        await self.ensure_schema()
        if conversation_id:
            cur = await self._db.execute(
                "SELECT id, skill, note, source, conversation_id, status, created_at, updated_at "
                "FROM skill_notes WHERE skill = ? AND source = ? AND conversation_id = ? "
                "ORDER BY id ASC LIMIT 1",
                (skill, source, conversation_id),
            )
            row = await cur.fetchone()
            if row:
                return self._row(row)
        return await self.add(
            skill,
            note,
            source=source,
            conversation_id=conversation_id,
        )

    async def get(self, note_id: int) -> dict[str, Any] | None:
        await self.ensure_schema()
        cur = await self._db.execute(
            "SELECT id, skill, note, source, conversation_id, status, created_at, updated_at "
            "FROM skill_notes WHERE id = ?", (note_id,),
        )
        row = await cur.fetchone()
        return self._row(row) if row else None

    async def list(self, skill: str, *, statuses: tuple[str, ...] = ("open", "proposed")) -> list[dict[str, Any]]:
        await self.ensure_schema()
        marks = ",".join("?" * len(statuses))
        cur = await self._db.execute(
            "SELECT id, skill, note, source, conversation_id, status, created_at, updated_at FROM skill_notes "
            f"WHERE skill = ? AND status IN ({marks}) ORDER BY id ASC",  # noqa: S608 — placeholders only
            (skill, *statuses),
        )
        return [self._row(r) for r in await cur.fetchall()]

    async def open_counts(self) -> dict[str, int]:
        """Open notes per skill: the deck's badge."""
        await self.ensure_schema()
        cur = await self._db.execute(
            "SELECT skill, COUNT(*) FROM skill_notes WHERE status = 'open' GROUP BY skill"
        )
        return {skill: int(n) for skill, n in await cur.fetchall()}

    async def set_status(self, ids: list[int], status: str) -> int:
        await self.ensure_schema()
        if not ids:
            return 0
        marks = ",".join("?" * len(ids))
        cur = await self._db.execute(
            f"UPDATE skill_notes SET status = ?, updated_at = ? WHERE id IN ({marks})",  # noqa: S608
            (status, datetime.now(UTC).isoformat(), *ids),
        )
        await self._db.commit()
        return int(cur.rowcount or 0)


# -- the /note command ------------------------------------------------------------

@dataclass(frozen=True)
class NoteCommand:
    skill: str  # the skill name it matched, "" when none did
    text: str   # the note ("" when the command had none)
    asked: str  # what the user typed as the skill


def parse_note_command(text: str, cfg: dict[str, Any], skill_names: dict[str, str]) -> NoteCommand | None:
    """``/note <skill> <fix>`` (or ``/note <skill>: <fix>``); None for anything else.

    ``skill_names`` maps a lower-cased name or title to the skill's name. The
    longest leading match wins, so a skill titled "Invoice review" is matched
    before one named "invoice"."""
    command = cfg.get("command") if isinstance(cfg.get("command"), dict) else {}
    word = str(command.get("word") or "").strip()
    if not word:
        return None
    m = re.match(rf"^\s*/{re.escape(word)}(?:\s+(.*))?\s*$", text or "", flags=re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    rest = (m.group(1) or "").strip()
    low = rest.lower()
    for key in sorted(skill_names, key=len, reverse=True):
        if low == key or low.startswith(key + " ") or low.startswith(key + ":"):
            body = rest[len(key):].lstrip(" :").strip()
            return NoteCommand(skill=skill_names[key], text=body, asked=rest[: len(key)])
    asked = rest.split(":", 1)[0].split(" ", 1)[0] if rest else ""
    return NoteCommand(skill="", text="", asked=asked)


def reply(cfg: dict[str, Any], key: str, **values: Any) -> str:
    replies = (cfg.get("command") or {}).get("replies") or {}
    text = str(replies.get(key) or "")
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


# -- drafting and applying a revision ----------------------------------------------

def build_prompt(skill_md: str, notes: list[dict[str, Any]]) -> str:
    lines = [f"{i}. {n['note']}" for i, n in enumerate(notes, 1)]
    return "CURRENT SKILL.md\n" + skill_md.strip() + "\n\nFIXES TO APPLY\n" + "\n".join(lines)


def frontmatter_name(text: str) -> str:
    """The ``name`` in a strictly parsed frontmatter block, or "" (a block that
    only a salvaging reader could read is not a valid skill)."""
    import yaml

    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, flags=re.DOTALL)
    if not m:
        return ""
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return ""
    return str(meta.get("name") or "") if isinstance(meta, dict) else ""


def clean_revision(raw: str) -> str:
    """Strip a code fence the model may have wrapped the file in."""
    text = (raw or "").strip()
    fence = re.match(r"^```[a-zA-Z]*\n(.*)\n```$", text, flags=re.DOTALL)
    return (fence.group(1) if fence else text).strip() + "\n"


async def draft_revision(
    llm: Any, skill_name: str, skill_md: str, notes: list[dict[str, Any]], cfg: dict[str, Any],
    *, model: str | None = None,
) -> tuple[str, Any]:
    """The revised SKILL.md and the LLM response. Raises ``RevisionError``."""
    if not notes:
        raise RevisionError("there are no open notes on this skill")
    if llm is None:
        raise RevisionError("no language model is available")
    try:
        response = await llm.complete(
            messages=[Message(role="user", content=build_prompt(skill_md, notes))],
            system=str(cfg.get("system_prompt") or "").strip(),
            max_tokens=int(cfg.get("max_tokens", 8000)),
            temperature=float(cfg.get("temperature", 0.2)),
            **({"model": model} if model else {}),
        )
    except Exception as exc:
        raise RevisionError(f"the drafting call failed ({type(exc).__name__})") from exc
    if str(getattr(response, "stop_reason", "") or "").lower() in _CUT_OFF:
        raise RevisionError("the revision was cut off at the length limit")
    revised = clean_revision(str(getattr(response, "content", "") or ""))
    if len(revised.strip()) < 20:
        raise RevisionError("the model returned an empty revision")
    if frontmatter_name(revised) != skill_name:
        raise RevisionError("the revision does not keep the skill's frontmatter and name")
    return revised, response


def revision_paths(skill_name: str) -> tuple[str, str]:
    """(logical SKILL.md path, logical revision.json path) of a pending revision."""
    base = f"{REVISIONS_DIR}/{skill_name}"
    return f"{base}/SKILL.md", f"{base}/revision.json"


def revision_meta(skill_name: str, skill_path: str, base_text: str, notes: list[dict[str, Any]],
                  model: str) -> str:
    return json.dumps({
        "skill": skill_name,
        "skill_path": skill_path,
        "base_hash": content_hash(base_text),
        "note_ids": [n["id"] for n in notes],
        "notes": [n["note"] for n in notes],
        "model": model,
        "created_at": datetime.now(UTC).isoformat(),
    }, ensure_ascii=False, indent=2)


def with_frontmatter_of(drafted: str, body: str) -> str:
    """``body`` under the frontmatter block of ``drafted`` (the viewer edits the body only)."""
    m = re.match(r"^(---\r?\n.*?\r?\n---\r?\n?)", drafted, flags=re.DOTALL)
    head = m.group(1) if m else ""
    if head and not head.endswith("\n"):
        head += "\n"
    return head + "\n" + body.strip() + "\n"
