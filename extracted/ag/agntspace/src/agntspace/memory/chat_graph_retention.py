"""ChatGraphRetentionService — hard-delete decayed chat-derived triples.

Second half of the chat-mention structural fix (2026-06-11). The
"marked, never deleted" epistemics rule is correct for knowledge the
graph is the source of truth for — but chat-derived rows are DERIVED
data whose ground truth (the conversations DB, the vault files) still
exists. Once the epistemics machinery has given up on such a row
(``status`` decayed/superseded/retracted or ``epistemic_status``
superseded/retracted) AND it has sat in that state past the retention
window, keeping the row is pure storage noise: it is already excluded
from every active query, it can be re-derived from the conversation
history if ever needed, and over years it dominates triples.json.

Scope is DELIBERATELY narrow — a triple is "chat-derived" only when one
of three explicit markers is present:

1. Its subject is a chat conversation node (registry entity whose
   ``canonical_name`` starts with ``"chat:"``) — legacy mention rows.
2. Its ``situational_context.context_type == "chat"`` — mention rows.
3. Any ``source_files`` entry starts with ``"conversation/"`` — the
   real-time chat extraction path (memory/engine.py).

Everything else — journal-derived, document-derived, dream-consolidated
hippocampal rows without chat markers — is OUT of scope. Their
"marked, never deleted" semantics are unchanged.

Strategy (Rule 12) lives in ``_meta/chat-graph-retention/config/
retention.yaml``: master switch, retention window, cadence, per-run
cap. The engine never raises into the heartbeat tick; every failure
mode degrades to a logged no-op.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

log = logging.getLogger(__name__)


# Last-resort defaults if retention.yaml is missing or malformed.
# Conservative: disabled until the YAML explicitly enables (the shipped
# YAML enables it, so a fresh vault gets retention on day one; a broken
# config falls back to OFF instead of deleting on stale knobs). Mirrors
# the graph-curator fallback posture.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback when YAML is missing
    "enabled": False,
    "retention_months": 6,
    "cadence_hours": 24.0,
    "max_deletions_per_run": 5000,
    "dry_run": False,
}

# Status values meaning "the epistemics machinery gave up on this row".
_GIVEN_UP_STATUS = {"decayed", "superseded", "retracted"}  # arch:deterministic — closed status enum from graph.py
_GIVEN_UP_EPISTEMIC = {"superseded", "retracted"}  # arch:deterministic — closed epistemic enum from graph.py

_AVG_DAYS_PER_MONTH = 30.44  # arch:deterministic — calendar constant


def _is_given_up(triple: dict) -> bool:
    """True iff the row is in a state active queries already exclude."""
    if triple.get("status") in _GIVEN_UP_STATUS:
        return True
    return triple.get("epistemic_status") in _GIVEN_UP_EPISTEMIC


def _is_chat_derived(triple: dict, chat_slugs: set[str]) -> bool:
    """True iff the row carries one of the three explicit chat markers."""
    if str(triple.get("subject") or "") in chat_slugs:
        return True
    sc = triple.get("situational_context")
    if isinstance(sc, dict) and sc.get("context_type") == "chat":
        return True
    return any(str(sf).startswith("conversation/") for sf in triple.get("source_files") or [])


def _expiry_marker(triple: dict) -> str:
    """The timestamp the retention window counts from.

    Preference order: ``t_expired`` (bi-temporal "when we gave up") →
    ``valid_until`` → ``last_encountered`` → ``source_date`` →
    ``t_created``. Empty string when nothing is parseable — the caller
    KEEPS such rows (conservative: no marker, no deletion).
    """
    for key in ("t_expired", "valid_until", "last_encountered", "source_date", "t_created"):
        value = triple.get(key)
        if value:
            return str(value)
    return ""


def _older_than_months(marker_iso: str, months: float, *, now: datetime | None = None) -> bool:
    """True iff ``marker_iso`` parses AND is older than the window.

    Unparseable / empty markers return False — a row whose age we cannot
    establish is KEPT.
    """
    if not marker_iso:
        return False
    raw = marker_iso.strip()
    try:
        # Accept bare dates ("2026-06-11") and full ISO timestamps.
        if len(raw) == 10:
            marker = datetime.fromisoformat(raw).replace(tzinfo=UTC)
        else:
            marker = datetime.fromisoformat(raw)
            if marker.tzinfo is None:
                marker = marker.replace(tzinfo=UTC)
    except Exception:  # noqa: BLE001
        return False
    ref = now or datetime.now(UTC)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=UTC)
    cutoff = ref - timedelta(days=months * _AVG_DAYS_PER_MONTH)
    return marker < cutoff


def _chat_entity_slugs(registry) -> set[str]:
    """Slugs of registry entities that are chat conversation nodes."""
    entities = getattr(registry, "_entities", {}) or {}
    out: set[str] = set()
    try:
        for slug, ent in entities.items():
            if isinstance(ent, dict) and str(ent.get("canonical_name") or "").startswith("chat:"):
                out.add(slug)
    except Exception:  # noqa: BLE001
        log.debug("chat-graph-retention: entity walk failed", exc_info=True)
    return out


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class ChatGraphRetentionService:
    """Heartbeat-driven hard-delete of expired chat-derived graph rows.

    Thin orchestrator over ``KnowledgeGraph.hard_delete_triples`` +
    ``delete_orphan_chat_entities``. All deps injected; missing deps
    degrade gracefully. ``run()`` is synchronous (file I/O in the save
    path) — the heartbeat hook MUST call it via ``asyncio.to_thread``
    (2026-06-06 lesson: sync I/O on the event loop wedges the server).
    """

    def __init__(
        self,
        *,
        graph: Any,
        skill_loader: Any | None = None,
        activity_logger: Any | None = None,
    ) -> None:
        self._graph = graph
        self._skill_loader = skill_loader
        self._activity = activity_logger

    # ── Config ──────────────────────────────────────────────────────

    def config(self) -> dict[str, Any]:
        """Load retention config from the skill YAML; fallback on any failure.

        Never raises. Numeric knobs are coerced + floored so a YAML typo
        can't produce a zero-month window that deletes everything.
        """
        merged = dict(_FALLBACK_CONFIG)
        if self._skill_loader is not None:
            try:
                data = self._skill_loader.load_skill_config_file(
                    "chat-graph-retention", "retention.yaml",
                )
                if isinstance(data, dict):
                    merged.update({k: v for k, v in data.items() if k in _FALLBACK_CONFIG})
            except Exception:  # noqa: BLE001
                log.debug("chat-graph-retention: config load failed", exc_info=True)
        # Hard floors in code, not just YAML (lessons.md 2026-04-29 —
        # detector precision floors are structural safety, users can't
        # relax beyond them). A retention window under 1 month would
        # delete rows the dream cycle may still consolidate.
        try:
            merged["retention_months"] = max(1.0, float(merged.get("retention_months", 6)))
        except Exception:  # noqa: BLE001
            merged["retention_months"] = 6.0
        try:
            merged["max_deletions_per_run"] = max(1, int(merged.get("max_deletions_per_run", 5000)))
        except Exception:  # noqa: BLE001
            merged["max_deletions_per_run"] = 5000
        try:
            merged["cadence_hours"] = max(1.0, float(merged.get("cadence_hours", 24.0)))
        except Exception:  # noqa: BLE001
            merged["cadence_hours"] = 24.0
        return merged

    # ── Run ─────────────────────────────────────────────────────────

    def run(self, *, dry_run: bool | None = None, now: datetime | None = None) -> dict:
        """Scan + hard-delete expired chat-derived rows. Never raises.

        Returns ``{enabled, dry_run, scanned, candidates, deleted,
        entities_deleted, capped, audit_path, reason?}``.
        """
        result: dict[str, Any] = {
            "enabled": True,
            "dry_run": bool(dry_run),
            "scanned": 0,
            "candidates": 0,
            "deleted": 0,
            "entities_deleted": 0,
            "capped": False,
            "audit_path": "",
        }
        try:
            cfg = self.config()
            if not bool(cfg.get("enabled", False)):
                result["enabled"] = False
                result["reason"] = "disabled"
                return result
            effective_dry = bool(cfg.get("dry_run", False)) if dry_run is None else bool(dry_run)
            result["dry_run"] = effective_dry
            months = float(cfg["retention_months"])
            cap = int(cfg["max_deletions_per_run"])

            graph = self._graph
            if graph is None:
                result["reason"] = "graph_not_wired"
                return result
            registry = getattr(graph, "registry", None) or getattr(graph, "_registry", None)
            chat_slugs = _chat_entity_slugs(registry) if registry is not None else set()

            triples = getattr(graph, "_triples", []) or []
            result["scanned"] = len(triples)
            candidates: list[dict] = []
            for t in triples:
                if not isinstance(t, dict):
                    continue
                if not _is_given_up(t):
                    continue
                if not _is_chat_derived(t, chat_slugs):
                    continue
                if not _older_than_months(_expiry_marker(t), months, now=now):
                    continue
                candidates.append(t)
            result["candidates"] = len(candidates)
            if not candidates:
                result["reason"] = "nothing_expired"
                return result

            if len(candidates) > cap:
                # Rule 20 — never a silent cap. Oldest-first so repeated
                # runs converge; the remainder is reported.
                candidates.sort(key=lambda t: _expiry_marker(t))
                candidates = candidates[:cap]
                result["capped"] = True
                log.info(
                    "chat-graph-retention: capped run at %d of %d expired rows; "
                    "remainder picked up next cadence",
                    cap, result["candidates"],
                )

            if effective_dry:
                result["reason"] = "dry_run"
                return result

            ids = [t.get("id") for t in candidates]
            compact_rows = [
                {
                    "id": t.get("id"),
                    "subject": t.get("subject"),
                    "predicate": t.get("predicate"),
                    "object": t.get("object"),
                    "status": t.get("status"),
                    "expired_marker": _expiry_marker(t),
                }
                for t in candidates
            ]
            deleted = graph.hard_delete_triples(ids, persist=False)
            entities_deleted: list[str] = []
            try:
                entities_deleted = graph.delete_orphan_chat_entities()
            except Exception:  # noqa: BLE001
                log.debug("chat-graph-retention: orphan entity cleanup failed", exc_info=True)
            result["deleted"] = deleted
            result["entities_deleted"] = len(entities_deleted)

            if deleted or entities_deleted:
                try:
                    graph._dirty = True  # noqa: SLF001
                    graph.save(force=True)
                    if registry is not None:
                        registry.save()
                except Exception:  # noqa: BLE001
                    log.exception("chat-graph-retention: persistence failed")
                result["audit_path"] = self._write_audit(
                    compact_rows, entities_deleted, months=months, capped=result["capped"],
                    candidates_total=result["candidates"],
                )
                self._emit_activity(result)
            return result
        except Exception:  # noqa: BLE001
            # The heartbeat tick must survive a broken retention pass.
            log.exception("chat-graph-retention: run failed")
            result["reason"] = "error"
            return result

    # ── Internals ───────────────────────────────────────────────────

    def _write_audit(
        self,
        rows: list[dict],
        entities_deleted: list[str],
        *,
        months: float,
        capped: bool,
        candidates_total: int,
    ) -> str:
        """Write the deletion audit artifact. Returns its path ('' on failure)."""
        writer = getattr(self._graph, "_writer", None)
        if writer is None:
            return ""
        now = _now_iso()
        audit = {
            "deleted_at": now,
            "retention_months": months,
            "deleted_count": len(rows),
            "candidates_total": candidates_total,
            "capped": capped,
            "deleted_entity_slugs": entities_deleted,
            "deleted_rows": rows,
            "note": (
                "Expired chat-derived rows hard-deleted by the retention "
                "service. These rows were already excluded from active "
                "queries (decayed/superseded/retracted); the conversations "
                "DB remains the ground truth."
            ),
        }
        path = f"memory/graph/retention-audit-{now.replace(':', '').replace('-', '')}.json"
        try:
            writer.write(
                path,
                json.dumps(audit, ensure_ascii=False, indent=2),
                trust_reason="graph_retention",
            )
            return path
        except Exception:  # noqa: BLE001
            log.exception("chat-graph-retention: audit artifact write failed")
            return ""

    def _emit_activity(self, result: dict) -> None:
        """Rule 13 — the deletion is a structured event the agent can see."""
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="memory",
                action="chat_graph_retention",
                summary=(
                    f"Retention: hard-deleted {result['deleted']} expired "
                    f"chat-derived triple(s)"
                    + (f", {result['entities_deleted']} orphan conversation node(s)"
                       if result["entities_deleted"] else "")
                ),
                importance="medium",
                details={k: v for k, v in result.items() if k != "enabled"},
            )
        except Exception:  # noqa: BLE001
            log.debug("chat-graph-retention: activity emit failed", exc_info=True)
