"""Autopilot: a temporary, user-initiated autonomy boost with an expiry.

CONTRACT.md promises this, and CONTRACT.md is the law (Rule 3):

    "When enabled: ... trusted domains auto-execute ...
     Set an expiry date and the agent reverts automatically:
     'Welcome back. Here's what happened.'"

Until 2026-07-16 none of it was true. The service held ``_enabled`` in memory,
NOTHING read it, and ``agntspace autopilot --on`` printed a green "Autopilot ON"
while changing nothing. This module makes the law true.

WHY THIS IS NOT REDUNDANT WITH TRUST
------------------------------------
Trust (Rule 18) is *learned* per-domain from evidence over weeks. Autopilot is
the user *declaring* "run autonomously until Friday, I'm away". Different
inputs, different lifetimes, same output — so autopilot does NOT introduce a
second autonomy gate. It feeds the ONE gate that already exists:

    effective = max(global_proactivity, domain_trust)      # trust/service.py

...by raising ``global_proactivity`` for the duration. Every checkpoint keeps
its single source of truth; nothing about the Bayesian machinery changes. A
second, parallel gate is exactly what Rule 18 centralizes against.

WHY THE STATE IS IN SQLITE, NOT IN MEMORY
-----------------------------------------
The old design could never have worked. Deployment is multiplexed — web,
worker, and scheduler are SEPARATE PROCESSES, each building its own ``app``
with its own ``app.state``. An in-memory flag set through the web process is
invisible to the worker and scheduler, which is exactly where the autonomous
work runs. The flag also died on every restart. Durable agent state lives in
SQLite (Architectural Requirement 2); this is why.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

log = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS autopilot_state (
    id          INTEGER PRIMARY KEY CHECK (id = 1),
    enabled     INTEGER NOT NULL DEFAULT 0,
    expires_at  TEXT    DEFAULT '',
    enabled_at  TEXT    DEFAULT ''
);
"""

# The level autopilot lifts global_proactivity to while active. Deliberately a
# module constant, not config: it is the DEFINITION of autopilot ("act as a
# Partner for a while"), not a tuning knob. A user who wants a different
# ceiling wants a different proactivity level, which the contract already has.
_AUTOPILOT_LEVEL = "partner"  # arch:deterministic — definition, not strategy


async def effective_proactivity(autopilot, base: str) -> str:
    """The proactivity the trust gate should use right now.

    ONE definition, called by all three Rule-18 checkpoints, so a fourth
    checkpoint added later has an obvious thing to call instead of an
    autopilot lookup to forget. Tolerates ``autopilot=None`` (unwired process,
    tests, minimal installs) by returning the base unchanged — an unavailable
    autopilot must degrade to the contract's own level, never to more autonomy.
    """
    if autopilot is None:
        return base
    try:
        return await autopilot.effective_proactivity(base)
    except Exception:
        # Fail-closed: an autopilot that errors must not grant autonomy.
        log.warning(
            "autopilot: proactivity resolution failed — falling back to the "
            "contract's own level", exc_info=True,
        )
        return base


class AutopilotService:
    """Temporary autonomy boost, persisted so every process sees it."""

    def __init__(self, db=None, decisions=None, activity=None, contract=None) -> None:
        self._db = db
        self._decisions = decisions
        self._activity = activity
        self._contract = contract
        self._initialized = False

    def _permitted(self) -> bool:
        """Does the contract permit autopilot at all? (Rule 3, default-deny.)

        This is what makes `rules.autopilot` — the CONTRACT.md `## Autopilot`
        Mode field — load-bearing rather than decorative. It had been parsed,
        displayed, and round-tripped by the UI while gating nothing.

        The split is deliberate: the CONTRACT grants the CAPABILITY, the CLI/API
        toggles the SESSION. Runtime state cannot live in the contract file —
        an expiry that auto-reverts would have to rewrite the user's own law to
        record it, and a hand-edited file cannot express "on until Friday".

        No contract wired ⇒ permitted, matching every other gate here: this
        object is constructed in tests and minimal installs without one, and a
        missing contract must not silently forbid a feature the user enabled.
        The real deployment always wires it.
        """
        if self._contract is None:
            return True
        try:
            return bool(self._contract.rules.autopilot)
        except Exception:
            log.warning(
                "autopilot: contract read failed — refusing to enable", exc_info=True,
            )
            return False

    async def initialize(self) -> None:
        """Create the state table. Safe to call repeatedly."""
        if self._initialized or self._db is None:
            self._initialized = True
            return
        try:
            await self._db.executescript(_SCHEMA)
            await self._db.commit()
            self._initialized = True
        except Exception:
            log.warning("autopilot: table init failed", exc_info=True)

    async def _read(self) -> tuple[bool, str, str]:
        """(enabled, expires_at, enabled_at). Fail-closed: errors ⇒ disabled.

        Fail-CLOSED is the load-bearing choice: an unreadable state row must
        never be interpreted as "autopilot on". The failure mode of guessing
        wrong here is autonomous action the user did not authorize.
        """
        if self._db is None:
            return False, "", ""
        try:
            cur = await self._db.execute(
                "SELECT enabled, expires_at, enabled_at FROM autopilot_state WHERE id = 1",
            )
            row = await cur.fetchone()
        except Exception:
            log.warning("autopilot: state read failed — treating as OFF", exc_info=True)
            return False, "", ""
        if not row:
            return False, "", ""
        return bool(row[0]), row[1] or "", row[2] or ""

    async def is_active(self) -> bool:
        """True when autopilot is on and unexpired.

        Expiry is evaluated on READ rather than by a timer: there is no
        scheduler tick that all three processes share, and a flag that expires
        only when some background job happens to run is a flag that stays on
        too long. Checking here means the very next gated action sees the
        truth, in whichever process asks.
        """
        enabled, expires_at, _ = await self._read()
        if not enabled:
            return False
        if expires_at and datetime.now(UTC).isoformat() > expires_at:
            await self._expire()
            return False
        return True

    async def _expire(self) -> None:
        """Auto-revert on expiry — the contract's promised behaviour."""
        summary = await self.disable(reason="expired")
        log.info(
            "Autopilot expired and auto-reverted. %d autonomous action(s) "
            "while it was on.", summary.get("actions_taken", 0),
        )

    async def effective_proactivity(self, base: str) -> str:
        """The proactivity the gate should use right now.

        THE seam. Callers pass their contract's `rules.proactivity`; while
        autopilot is active this returns the autopilot level instead, and
        `max(global_proactivity, domain_trust)` in trust/service.py does the
        rest untouched.

        Never LOWERS the base: a user whose contract already says `partner`
        does not get demoted by an autopilot that expired. `max` semantics all
        the way down.
        """
        if not await self.is_active():
            return base
        from agntspace.trust.service import _TRUST_LEVEL_INDEX, TRUST_LEVELS

        base_idx = _TRUST_LEVEL_INDEX.get((base or "").capitalize(), 1)
        auto_idx = _TRUST_LEVEL_INDEX.get(_AUTOPILOT_LEVEL.capitalize(), 3)
        return TRUST_LEVELS[max(base_idx, auto_idx)].lower()

    async def enable(self, until: str | None = None) -> dict:
        """Turn autopilot on, optionally until a YYYY-MM-DD date (inclusive).

        Raises PermissionError when the contract withholds it — the contract is
        the law, and routing around it in code is exactly what Rule 3 forbids.
        """
        if not self._permitted():
            raise PermissionError(
                "CONTRACT.md does not permit autopilot. Set '## Autopilot' "
                "Mode to 'on' to allow it."
            )
        await self.initialize()
        now = datetime.now(UTC).isoformat()
        expires_at = f"{until}T23:59:59+00:00" if until else ""
        if self._db is not None:
            try:
                await self._db.execute(
                    "INSERT INTO autopilot_state (id, enabled, expires_at, enabled_at) "
                    "VALUES (1, 1, ?, ?) "
                    "ON CONFLICT(id) DO UPDATE SET enabled=1, expires_at=?, enabled_at=?",
                    (expires_at, now, expires_at, now),
                )
                await self._db.commit()
            except Exception:
                log.warning("autopilot: enable failed", exc_info=True)
                raise
        await self._record(
            "autopilot_enabled",
            f"User enabled autopilot{f' until {until}' if until else ''}",
            {"until": until or "", "level": _AUTOPILOT_LEVEL},
        )
        log.info("Autopilot enabled (expires: %s)", expires_at or "never")
        return await self.status()

    async def disable(self, *, reason: str = "user") -> dict:
        """Turn autopilot off and return the "welcome back" summary.

        The summary is DERIVED from the decision log, not from a notification
        queue. The old design queued notifications in memory — which meant the
        digest was empty after any restart, empty in every process that didn't
        queue it, and empty in practice because nothing ever called
        `queue_notification`. The decision log is already the ground truth of
        what the agent actually did, it is already durable, and it is already
        shared by every process. One source, no parallel bookkeeping to drift.
        """
        enabled, _expires, enabled_at = await self._read()
        if self._db is not None:
            try:
                await self._db.execute(
                    "INSERT INTO autopilot_state (id, enabled, expires_at, enabled_at) "
                    "VALUES (1, 0, '', '') "
                    "ON CONFLICT(id) DO UPDATE SET enabled=0, expires_at='', enabled_at=''",
                )
                await self._db.commit()
            except Exception:
                log.warning("autopilot: disable failed", exc_info=True)

        actions = await self._actions_since(enabled_at) if enabled_at else []
        if enabled:
            await self._record(
                "autopilot_disabled",
                f"Autopilot turned off ({reason}); {len(actions)} autonomous action(s) taken",
                {"reason": reason, "actions_taken": len(actions)},
            )
        return {
            "was_enabled": enabled,
            "reason": reason,
            "since": enabled_at,
            "actions_taken": len(actions),
            "actions": actions,
        }

    async def _actions_since(self, since_iso: str) -> list[dict]:
        """Autonomous decisions recorded while autopilot was on, newest first."""
        if self._decisions is None or not since_iso:
            return []
        try:
            rows = await self._decisions.query(since=since_iso, limit=500)
        except Exception:
            log.debug("autopilot: welcome-back summary query failed", exc_info=True)
            return []
        return [
            {
                "ts": r.get("ts", ""),
                "actor": r.get("actor", ""),
                "action_type": r.get("action_type", ""),
                "action_target": r.get("action_target", ""),
                "rationale": r.get("rationale", ""),
            }
            for r in rows
            if r.get("actor") != "user"
        ]

    async def status(self) -> dict:
        """Current state. `active` is the truth; `enabled` is the stored flag.

        They differ exactly when a stored expiry has passed and nothing has
        asked yet — which is why both are reported rather than one collapsed
        boolean (Rule 20).
        """
        enabled, expires_at, enabled_at = await self._read()
        return {
            "enabled": enabled,
            "active": await self.is_active(),
            "expires": expires_at or None,
            "since": enabled_at or None,
            "level": _AUTOPILOT_LEVEL if enabled else "",
        }

    async def _record(self, action: str, summary: str, details: dict) -> None:
        """Rule 13 — a manual autonomy change the agent must know about."""
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="security",
                action=action,
                summary=summary,
                details=details,
                importance="high",
            )
        except Exception:
            log.debug("autopilot: activity record failed", exc_info=True)
