"""Routine feedback learner (Rule 27, bots A3 pass 3, 2026-09-02).

Where the user corrects a routine — edits the agent's draft before saving
it, edits a routine's task/schedule on /routines, or rates a routine's
result down in its thread — the correction is RECORDED (a correction log,
mechanism 2 of the correction-loop guard) and READ BACK: the runner
appends the agent's recent corrections to every run's task, and the
``draft_automation`` tool hands them to the agent before it drafts. One
correction is enough to change the next run (Rule 27b); the log only ever
holds ``source`` values from ``USER_CORRECTION_SOURCES`` (never the agent's
own output, Rule 27d). Thresholds live in
``_meta/routine-learning/config/learning.yaml``.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

log = logging.getLogger(__name__)

USER_CORRECTION_SOURCES = frozenset({"user_override"})

_DDL = """
CREATE TABLE IF NOT EXISTS routine_corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_key TEXT NOT NULL,
    routine TEXT NOT NULL DEFAULT '',
    field TEXT NOT NULL,
    before TEXT NOT NULL DEFAULT '',
    after TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'user_override',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_routine_corrections_agent ON routine_corrections(agent_key, id);
"""

_FALLBACK_CONFIG = {  # arch:deterministic — degraded-mode fallback; canonical knobs in _meta/routine-learning/config/learning.yaml
    "enabled": True,
    "max_examples": 5,
    "max_age_days": 60,
    "max_value_chars": 160,
}


class RoutineLearning:
    def __init__(self, db: Any, *, config: dict | None = None) -> None:
        self._db = db
        self._config = {**_FALLBACK_CONFIG, **{k: v for k, v in (config or {}).items() if v is not None}}
        self._ready = False

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    async def ensure_schema(self) -> None:
        if self._ready or self._db is None:
            return
        await self._db.executescript(_DDL)
        await self._db.commit()
        self._ready = True

    async def record_correction(
        self,
        agent_key: str,
        *,
        field: str,
        before: str,
        after: str,
        routine: str = "",
        source: str = "user_override",
    ) -> int:
        """Store one correction. ``source`` outside the user vocabulary is
        refused (returns 0) — the log must never contain agent output."""
        if self._db is None or source not in USER_CORRECTION_SOURCES:
            return 0
        await self.ensure_schema()
        cap = int(self._config.get("max_value_chars", 160))
        cursor = await self._db.execute(
            "INSERT INTO routine_corrections (agent_key, routine, field, before, after, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            ((agent_key or "").strip(), routine or "", field, (before or "")[:cap], (after or "")[:cap],
             source, datetime.now(UTC).isoformat()),
        )
        await self._db.commit()
        return int(cursor.lastrowid or 0)

    async def recent_corrections(
        self, agent_key: str, *, limit: int | None = None, max_age_days: int | None = None,
    ) -> list[dict[str, Any]]:
        """The user's corrections for this agent, newest first — only rows whose
        ``source`` is in ``USER_CORRECTION_SOURCES``."""
        if self._db is None:
            return []
        await self.ensure_schema()
        n = int(limit if limit is not None else self._config.get("max_examples", 5))
        days = int(max_age_days if max_age_days is not None else self._config.get("max_age_days", 60))
        cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat()
        placeholders = ",".join("?" for _ in USER_CORRECTION_SOURCES)
        cursor = await self._db.execute(
            "SELECT routine, field, before, after, source, created_at FROM routine_corrections "
            f"WHERE agent_key = ? AND created_at >= ? AND source IN ({placeholders}) "
            "ORDER BY id DESC LIMIT ?",
            ((agent_key or "").strip(), cutoff, *sorted(USER_CORRECTION_SOURCES), n),
        )
        rows = await cursor.fetchall()
        return [
            {"routine": r[0], "field": r[1], "before": r[2], "after": r[3], "source": r[4], "created_at": r[5]}
            for r in rows
        ]

    async def count_corrections(self, agent_key: str) -> int:
        if self._db is None:
            return 0
        await self.ensure_schema()
        cursor = await self._db.execute(
            "SELECT COUNT(*) FROM routine_corrections WHERE agent_key = ?", ((agent_key or "").strip(),),
        )
        row = await cursor.fetchone()
        return int(row[0]) if row else 0

    async def guidance(self, agent_key: str) -> str:
        """The block a run (or a draft) carries so the correction changes the
        next output — '' when disabled or nothing was ever corrected."""
        if not self.enabled:
            return ""
        rows = await self.recent_corrections(agent_key)
        if not rows:
            return ""
        lines = ["[What the user corrected on this agent's routines before — apply the same preferences now]"]
        for r in rows:
            where = f" (routine {r['routine']})" if r.get("routine") else ""
            if r["field"] == "result":
                lines.append(f"- rated a run's result DOWN{where}: {r['before'][:120]!r} — do it differently.")
            elif r["after"]:
                lines.append(f"- {r['field']}: {r['before'][:120]!r} → {r['after'][:120]!r}{where}")
            else:
                lines.append(f"- {r['field']}: removed {r['before'][:120]!r}{where}")
        return "\n".join(lines)
