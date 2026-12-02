"""Feature-liveness detector — does the shipped machinery actually produce?

Rule 21 (every gap the agent observes becomes a user-reviewable proposal)
applied to the deadest gap of all: a subsystem that was built, tested,
merged, written up in ``whats-built.md`` — and then silently produced
nothing in production for months.

The 2026-07-09 SOTA audit needed ten agents and a day to find that the
counterfactual layer had 0 rows ever, the prediction loop had resolved 0
of 25 predictions since May, and WorkflowSupervisor had 0 executions in
74 days across 18,437 decision rows. Nobody lied; the wiring leaked
between the module and production and nobody noticed, because **a user
notices a broken button and nobody notices a dream phase that quietly
writes nothing at 3 AM.** "Wolf didn't complain" was never evidence.

This module turns that episodic audit into a daily question with a SQL
answer. It is deliberately unclever:

  * **No LLM.** It cannot hallucinate a subsystem into aliveness.
  * **Read-only.** Every query opens its DB ``mode=ro`` through a
    short-lived stdlib connection on a worker thread — it cannot wedge
    the app's writers (see the 2026-07-14 SQLITE_BUSY_SNAPSHOT incident)
    and it cannot mutate anything it measures.
  * **It reports an operational error, not a diagnosed code bug.** Missing
    the declared production cadence is the confirmed failure; the detector
    does not pretend to know whether code, scheduling, configuration, input,
    or instrumentation caused it.

Strategy — which subsystems, what counts as evidence, how much silence is
tolerable — lives entirely in ``_meta/feature-liveness-detect/config/
detect.yaml`` (Rule 12). This file is the engine that runs it.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    CapabilityProposal,
    list_pending,
    pending_dir,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "feature-liveness"


def _ack_path(vault_dir: Path, proposal_id: str) -> Path:
    return (
        pending_dir(vault_dir, _KIND).parent
        / "feature-liveness-acknowledged"
        / f"{proposal_id}.json"
    )


def acknowledge_incident(vault_dir: Path, proposal: CapabilityProposal) -> bool:
    """Consume the card and remember the exact measured incident reviewed."""
    path = _ack_path(vault_dir, proposal.proposal_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "proposal_id": proposal.proposal_id,
        "target": proposal.target,
        "count": proposal.payload.get("count"),
        "last_seen": proposal.payload.get("last_seen"),
        "acknowledged_at": datetime.now(UTC).isoformat(),
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)
    return reject_proposal(vault_dir, _KIND, proposal.proposal_id)


def _same_acknowledged_incident(
    vault_dir: Path, proposal_id: str, count: int, last_seen: str
) -> bool:
    path = _ack_path(vault_dir, proposal_id)
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return False
    if body.get("count") == count and body.get("last_seen") == last_seen:
        return True
    path.unlink(missing_ok=True)
    return False


# Only a bare SELECT may reach a database from here. Anything else is a
# config bug, and a config bug that mutates the user's data would be an
# unforgivable one for a module whose whole job is to observe.
# arch:deterministic — read-only enforcement, not strategy
_SELECT_ONLY_RE = re.compile(r"^\s*SELECT\b", re.IGNORECASE)
_FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)

_VALID_DBS = ("agntspace", "audit", "automation", "graph")  # fmt: skip  # arch:deterministic — the four per-vault DB files main.py wires into db_paths; a schema fact, not a policy


@dataclass
class SubsystemSpec:
    """One declared subsystem, straight from detect.yaml."""

    key: str
    title: str
    produces: str = ""
    db: str = ""
    table: str = ""
    sql: str = ""
    cadence_days: float = 1.0
    min_expected: int = 0
    audit_finding: str = ""
    evidence_since: str = ""
    enabled: bool = True

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SubsystemSpec | None:
        """Defensive parse — a malformed entry is skipped, never fatal."""
        key = str(raw.get("key") or "").strip()
        if not key:
            return None
        try:
            cadence = float(raw.get("cadence_days", 1.0))
        except (TypeError, ValueError):
            cadence = 1.0
        try:
            min_expected = int(raw.get("min_expected", 0))
        except (TypeError, ValueError):
            min_expected = 0
        return cls(
            key=key,
            title=str(raw.get("title") or key),
            produces=str(raw.get("produces") or ""),
            db=str(raw.get("db") or "").strip(),
            table=str(raw.get("table") or "").strip(),
            sql=str(raw.get("sql") or "").strip(),
            cadence_days=cadence,
            min_expected=min_expected,
            audit_finding=str(raw.get("audit_finding") or ""),
            evidence_since=str(raw.get("evidence_since") or "").strip(),
            enabled=bool(raw.get("enabled", True)),
        )


@dataclass
class LivenessFinding:
    """A subsystem that declared a cadence and produced nothing in it."""

    spec: SubsystemSpec
    count: int
    last_seen: str
    window_days: float

    @property
    def last_seen_label(self) -> str:
        return self.last_seen or "never"


def validate_sql(sql: str) -> str:
    """Return an error string, or "" when the statement is a safe SELECT."""
    if not sql:
        return "sql is empty"
    if not _SELECT_ONLY_RE.match(sql):
        return "sql must start with SELECT"
    if _FORBIDDEN_SQL_RE.search(sql):
        return "sql contains a mutating/attaching keyword"
    if ";" in sql.rstrip().rstrip(";"):
        return "sql must be a single statement"
    return ""


def parse_subsystems(config: dict) -> list[SubsystemSpec]:
    raw = config.get("subsystems")
    if not isinstance(raw, list):
        return []
    out: list[SubsystemSpec] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        if (spec := SubsystemSpec.from_dict(item)) is not None:
            out.append(spec)
    return out


def _parse_ts(value: str) -> datetime | None:
    """Parse the timestamp shapes these tables actually carry.

    Real examples measured 2026-07-15:
      cost_log.timestamp     '2026-07-15T03:00:36.123647+00:00'
      triples.t_created      '2026-07-15T06:02:46Z'
      activity_events.ts     '2026-07-09T19:18:36.166966+02:00'
    """
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def evaluate(
    spec: SubsystemSpec,
    count: int,
    last_seen: str,
    *,
    now: datetime,
    window_tolerance: float,
) -> LivenessFinding | None:
    """Decide whether one measured subsystem looks dead.

    Dead means: the count is at/below ``min_expected``, OR nothing has been
    produced inside the window. The window is the subsystem's own declared
    cadence times the tolerance — a weekly phase gets more slack than a
    6-hourly one.
    """
    window_days = max(0.01, spec.cadence_days * max(1.0, window_tolerance))

    if count <= spec.min_expected:
        return LivenessFinding(spec, count, last_seen, window_days)

    ts = _parse_ts(last_seen)
    if ts is None:
        # It produced rows but we cannot date them — that is not evidence
        # of death. Say nothing rather than guess (Rule 16).
        return None
    if now - ts > timedelta(days=window_days):
        return LivenessFinding(spec, count, last_seen, window_days)
    return None


def evidence_too_young(spec: SubsystemSpec, *, now: datetime, window_days: float) -> bool:
    """True when the EVIDENCE SOURCE is younger than the window.

    Instrumentation that shipped last week cannot prove a weekly phase
    never ran. Without this, every subsystem whose telemetry is newer than
    its cadence would be flagged dead on day one — a guaranteed false
    positive, which is exactly the kind of untrustworthy number that gets
    a guard ignored and then deleted.
    """
    if not spec.evidence_since:
        return False
    try:
        since = date.fromisoformat(spec.evidence_since)
    except ValueError:
        return False
    age_days = (now.date() - since).days
    return age_days < window_days


class FeatureLivenessDetector:
    """Heartbeat-driven liveness scan over the declared subsystems."""

    def __init__(
        self,
        vault_dir: Path,
        db_paths: dict[str, Path],
        *,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = Path(vault_dir)
        # name -> file path. Missing entries just skip their subsystems:
        # a vault without graph.db is a vault whose graph subsystems have
        # no evidence surface, not a vault full of dead features.
        self._db_paths = {k: Path(v) for k, v in (db_paths or {}).items()}
        self._config = dict(config or {})
        self._activity = None
        self._decisions = None

    # ── config accessors (heartbeat contract: enabled + cadence_hours) ──

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    @property
    def window_tolerance(self) -> float:
        try:
            return float(self._config.get("window_tolerance", 2.0))
        except (TypeError, ValueError):
            return 2.0

    @property
    def min_vault_age_days(self) -> int:
        try:
            return int(self._config.get("min_vault_age_days", 7))
        except (TypeError, ValueError):
            return 7

    @property
    def subsystems(self) -> list[SubsystemSpec]:
        return parse_subsystems(self._config)

    # ── measurement ──

    def _query_sync(self, db_path: Path, sql: str) -> tuple[int, str]:
        """Run one read-only query. Returns (count, last_seen)."""
        uri = f"file:{db_path.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5.0)
        try:
            row = conn.execute(sql).fetchone()
        finally:
            conn.close()
        if not row:
            return 0, ""
        count = int(row[0] or 0)
        last_seen = str(row[1] or "") if len(row) > 1 else ""
        return count, last_seen

    async def measure(self, spec: SubsystemSpec) -> tuple[int, str] | None:
        """Measure one subsystem. None when it cannot be measured."""
        if spec.db not in self._db_paths:
            return None
        db_path = self._db_paths[spec.db]
        if not db_path.exists():
            return None
        if err := validate_sql(spec.sql):
            log.warning(
                "feature-liveness: subsystem %s has invalid sql (%s) — skipped",
                spec.key,
                err,
            )
            return None
        try:
            return await asyncio.to_thread(self._query_sync, db_path, spec.sql)
        except sqlite3.Error as exc:
            # A missing table/column is a config bug, not a dead feature.
            # Never convert "I could not measure" into "it is dead".
            log.warning(
                "feature-liveness: query failed for %s (%s) — skipped, NOT reported dead",
                spec.key,
                exc,
            )
            return None

    def _vault_age_days(self, now: datetime) -> float:
        """Age of this vault, from the agntspace/ dir's mtime.

        Best-effort: an unreadable path returns a large age so a real
        install is never silenced by a stat failure.
        """
        marker = self._vault_dir / "agntspace"
        try:
            created = datetime.fromtimestamp(marker.stat().st_ctime, UTC)
        except OSError:
            return 10_000.0
        return max(0.0, (now - created).total_seconds() / 86400.0)

    # ── the heartbeat entry point ──

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Returns a report; never raises into the heartbeat."""
        report: dict[str, Any] = {
            "subsystems_scanned": 0,
            "dead_found": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "resolved": 0,
            "skipped_unmeasurable": 0,
            "skipped_young_evidence": 0,
            "alive": [],
            "dead": [],
        }
        if not self.enabled:
            report["skipped"] = "disabled"
            return report

        now = datetime.now(UTC)
        if self._vault_age_days(now) < self.min_vault_age_days:
            report["skipped"] = "vault_too_young"
            return report

        try:
            all_specs = self.subsystems
            specs = [s for s in all_specs if s.enabled]
        except Exception as exc:  # pragma: no cover — defensive
            report["error"] = f"config: {exc}"
            return report

        pending_ids: set[str] = set()
        if self.skip_if_pending:
            try:
                pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
            except Exception:
                log.debug("feature-liveness: pending scan failed", exc_info=True)

        # Disabling an expectation is an explicit configuration decision, so
        # it closes any incident for that subsystem. Acknowledging consumes
        # the current review card and suppresses that exact measurement.
        # Unregistered targets are left alone: silently
        # deleting evidence because a registry entry disappeared would make a
        # configuration mistake look like recovery.
        for spec in all_specs:
            proposal_id = stable_proposal_id(_KIND, spec.key)
            if not spec.enabled and proposal_id in pending_ids:
                if reject_proposal(self._vault_dir, _KIND, proposal_id):
                    pending_ids.discard(proposal_id)
                    report["resolved"] += 1

        for spec in specs:
            report["subsystems_scanned"] += 1
            measured = await self.measure(spec)
            if measured is None:
                report["skipped_unmeasurable"] += 1
                continue
            count, last_seen = measured

            window_days = max(0.01, spec.cadence_days * max(1.0, self.window_tolerance))
            if evidence_too_young(spec, now=now, window_days=window_days):
                report["skipped_young_evidence"] += 1
                continue

            finding = evaluate(
                spec, count, last_seen, now=now, window_tolerance=self.window_tolerance
            )
            if finding is None:
                report["alive"].append({"key": spec.key, "count": count, "last_seen": last_seen})
                proposal_id = stable_proposal_id(_KIND, spec.key)
                if proposal_id in pending_ids and reject_proposal(
                    self._vault_dir, _KIND, proposal_id
                ):
                    pending_ids.discard(proposal_id)
                    report["resolved"] += 1
                _ack_path(self._vault_dir, proposal_id).unlink(missing_ok=True)
                continue

            report["dead_found"] += 1
            report["dead"].append(
                {"key": spec.key, "count": count, "last_seen": finding.last_seen_label}
            )

            if self.skip_if_pending and stable_proposal_id(_KIND, spec.key) in pending_ids:
                report["skipped_dedup"] += 1
                continue

            proposal_id = stable_proposal_id(_KIND, spec.key)
            if _same_acknowledged_incident(
                self._vault_dir, proposal_id, count, finding.last_seen_label
            ):
                report["skipped_dedup"] += 1
                continue

            proposal, err = write_proposal(
                self._vault_dir,
                _KIND,
                target=spec.key,
                title=f"Feature error: {spec.title} is not producing expected evidence",
                description=(
                    f"{spec.title} should be producing {spec.produces or 'output'}, "
                    f"but has produced nothing measurable in the last "
                    f"{finding.window_days:g} day(s)."
                ),
                rationale=self._rationale(finding),
                examples=[f"{spec.db}.db: {spec.sql}"],
                payload={
                    "key": spec.key,
                    "db": spec.db,
                    "table": spec.table,
                    "sql": spec.sql,
                    "count": count,
                    "min_expected": spec.min_expected,
                    "last_seen": finding.last_seen_label,
                    "window_days": finding.window_days,
                    "cadence_days": spec.cadence_days,
                    "audit_finding": spec.audit_finding,
                },
            )
            if proposal is None:
                report.setdefault("write_errors", []).append({"key": spec.key, "error": err})
                continue
            report["proposals_written"] += 1
            self._emit(spec, finding)

        return report

    @staticmethod
    def _rationale(f: LivenessFinding) -> str:
        spec = f.spec
        lines = [
            f"Measured: {f.count} row(s), last seen {f.last_seen_label}.",
            f"Declared cadence: every {spec.cadence_days:g} day(s); "
            f"silence tolerated up to {f.window_days:g} day(s).",
            f"Evidence query ({spec.db}.db): {spec.sql}",
        ]
        if spec.audit_finding:
            lines.append(f"Audit history: {spec.audit_finding}")
        lines.append(
            "This is a measurement, not a verdict: the subsystem declared a "
            "cadence and produced nothing inside it. If the feature is "
            "legitimately unused on this vault, set enabled: false on its "
            "registry entry in _meta/feature-liveness-detect/config/detect.yaml "
            "with a note saying why — dismissing this proposal only silences it "
            "until the next scan."
        )
        return "\n".join(lines)

    def _emit(self, spec: SubsystemSpec, finding: LivenessFinding) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="system",
                action="feature_liveness_gap",
                summary=(
                    f"'{spec.title}' has produced nothing in "
                    f"{finding.window_days:g} day(s) — review at /proposals"
                ),
                details={
                    "key": spec.key,
                    "count": finding.count,
                    "last_seen": finding.last_seen_label,
                    "window_days": finding.window_days,
                },
                importance="high",
            )
        except Exception:
            log.debug("feature-liveness: activity emit failed", exc_info=True)
