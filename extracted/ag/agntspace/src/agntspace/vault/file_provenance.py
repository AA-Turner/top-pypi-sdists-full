"""Per-file provenance — WHO wrote a vault file, with WHAT, and WHY.

Reverse-lookup over the audit.db substrate: ``scope_file_writes`` (path-indexed)
joined by ``correlation_id`` to ``decision_log`` (actor / skill / rationale /
trust), ``cost_log`` (model / provider / tier / tokens), and
``activity_events``. One aggregation helper shared by the HTTP route
(``GET /api/provenance/file``) and the ``query_provenance`` agent tool, per the
Rule-25 shared-path rule: the number the agent quotes and the number the UI
shows come from the same query.

Not joined: ``dispatch_log`` carries no ``correlation_id`` column — per-subagent
attribution comes from ``decision_log.actor``, which every dispatched decision
row already carries.

All reads take the audit.db aiosqlite handle (``app.state.audit_db_read``
fallback chain — see ``api/routes/decisions.py:_scope_writes_db`` for why the
main ``app.state.db`` handle must NOT be used: the table moved in Stage B.2).
Callers are responsible for draining the recorder first
(``app.state.scope_writes.flush()``) so read-after-write is consistent.
"""

from __future__ import annotations

import json
from typing import Any

# Per-scope caps for the joined detail lists. The true totals are always
# reported alongside (Rule 20 — a slice is not a total); the caps only bound
# payload size for pathological scopes (a long chat http-* scope can carry
# hundreds of activity events).
_MAX_DECISIONS_PER_SCOPE = 25
_MAX_ACTIVITY_PER_SCOPE = 10


def normalize_logical_path(path: str) -> str:
    """Normalize a caller-supplied vault path to the recorder's stored form.

    ``scope_file_writes.path`` holds the LOGICAL vault path exactly as passed
    to ``VaultWriter.write()`` — forward slashes, no leading slash.
    """
    return path.strip().replace("\\", "/").lstrip("/")


def _loads(raw: Any) -> Any:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return None


async def count_file_writes(db, path: str) -> int:
    """True COUNT(*) of write rows for a logical path (Rule 20: never len())."""
    cursor = await db.execute(
        "SELECT COUNT(*) FROM scope_file_writes WHERE path = ?",
        (normalize_logical_path(path),),
    )
    row = await cursor.fetchone()
    return int(row[0]) if row else 0


async def _fetch_write_rows(db, path: str, limit: int, offset: int) -> list[dict]:
    cursor = await db.execute(
        """SELECT id, correlation_id, action, pre_hash, history_version,
                  post_hash, written_at
           FROM scope_file_writes
           WHERE path = ?
           ORDER BY written_at DESC, id DESC
           LIMIT ? OFFSET ?""",
        (normalize_logical_path(path), limit, offset),
    )
    rows = await cursor.fetchall()
    return [
        {
            "id": int(r[0]),
            "correlation_id": str(r[1]),
            "action": str(r[2]),
            "pre_hash": r[3],
            "history_version": r[4],
            "post_hash": r[5],
            "written_at": str(r[6]),
        }
        for r in rows
    ]


async def _fetch_decisions(db, cids: list[str]) -> tuple[dict, dict]:
    """Decisions per correlation id: ({cid: [rows]}, {cid: true_total})."""
    if not cids:
        return {}, {}
    marks = ",".join("?" for _ in cids)
    cursor = await db.execute(
        f"""SELECT correlation_id, ts, actor, action_type, action_target,
                   contract_action, contract_result, rationale, context_skills,
                   trust_level, trust_domain, details
            FROM decision_log
            WHERE correlation_id IN ({marks})
            ORDER BY ts ASC, id ASC""",
        cids,
    )
    rows = await cursor.fetchall()
    by_cid: dict[str, list[dict]] = {}
    totals: dict[str, int] = {}
    for r in rows:
        cid = str(r[0])
        totals[cid] = totals.get(cid, 0) + 1
        bucket = by_cid.setdefault(cid, [])
        if len(bucket) >= _MAX_DECISIONS_PER_SCOPE:
            continue
        details = _loads(r[11])
        bucket.append(
            {
                "ts": str(r[1]),
                "actor": r[2],
                "action_type": r[3],
                "action_target": r[4],
                "contract_action": r[5],
                "contract_result": r[6],
                "rationale": r[7] or "",
                "skills": _loads(r[8]) or [],
                "trust_level": r[9],
                "trust_domain": r[10],
                # Compaction runs stamp their inputs via
                # ScopedOperationHandle.extra_details["source_files"].
                "source_files": (details or {}).get("source_files"),
            }
        )
    return by_cid, totals


async def _fetch_models(db, cids: list[str]) -> dict[str, list[dict]]:
    """LLM usage per correlation id, aggregated per model/provider/tier."""
    if not cids:
        return {}
    marks = ",".join("?" for _ in cids)
    cursor = await db.execute(
        f"""SELECT correlation_id, model, provider, tier_resolved, mode,
                   COUNT(*), SUM(input_tokens), SUM(output_tokens)
            FROM cost_log
            WHERE correlation_id IN ({marks})
            GROUP BY correlation_id, model, provider, tier_resolved, mode
            ORDER BY COUNT(*) DESC""",
        cids,
    )
    rows = await cursor.fetchall()
    by_cid: dict[str, list[dict]] = {}
    for r in rows:
        by_cid.setdefault(str(r[0]), []).append(
            {
                "model": r[1],
                "provider": r[2],
                "tier": r[3],
                "mode": r[4],
                "calls": int(r[5] or 0),
                "input_tokens": int(r[6] or 0),
                "output_tokens": int(r[7] or 0),
            }
        )
    return by_cid


async def _fetch_activity(db, cids: list[str]) -> tuple[dict, dict]:
    """Activity events per correlation id: ({cid: [rows]}, {cid: true_total})."""
    if not cids:
        return {}, {}
    marks = ",".join("?" for _ in cids)
    cursor = await db.execute(
        f"""SELECT correlation_id, ts, category, action, summary, importance
            FROM activity_events
            WHERE correlation_id IN ({marks})
            ORDER BY ts ASC, id ASC""",
        cids,
    )
    rows = await cursor.fetchall()
    by_cid: dict[str, list[dict]] = {}
    totals: dict[str, int] = {}
    for r in rows:
        cid = str(r[0])
        totals[cid] = totals.get(cid, 0) + 1
        bucket = by_cid.setdefault(cid, [])
        if len(bucket) >= _MAX_ACTIVITY_PER_SCOPE:
            continue
        bucket.append(
            {
                "ts": str(r[1]),
                "category": r[2],
                "action": r[3],
                "summary": r[4],
                "importance": r[5],
            }
        )
    return by_cid, totals


def _summarize_scope(decisions: list[dict], models: list[dict]) -> dict:
    """Headline attribution for one write: distinct actors/skills + primary rationale.

    The primary decision is the LAST one in the scope — for Tier-B
    ``scoped_operation`` chains that is the exit decision carrying the
    operation's rationale and mutation snapshot.
    """
    actors: list[str] = []
    skills: list[str] = []
    for d in decisions:
        a = d.get("actor")
        if a and a not in actors:
            actors.append(a)
        for s in d.get("skills") or []:
            if s and s not in skills:
                skills.append(s)
    primary = decisions[-1] if decisions else None
    return {
        "actors": actors,
        "skills": skills,
        "rationale": (primary or {}).get("rationale", ""),
        "action_type": (primary or {}).get("action_type"),
        # Explicit truthfulness flag: a scope with LLM-shaped decisions but
        # zero cost rows means the model was NOT recorded (e.g. pre-fix
        # dream-phase writes) — the UI must say "not recorded", never guess.
        "model_recorded": bool(models),
    }


async def build_file_provenance(
    db, path: str, *, limit: int = 20, offset: int = 0
) -> dict:
    """Full provenance payload for one vault file — Rule 20 shape.

    Returns ``{path, items, total, has_more}`` where ``total`` is the true
    write count for the path and each item is one write joined to its
    correlation scope's decisions, model usage, and activity events.
    """
    logical = normalize_logical_path(path)
    limit = max(1, min(int(limit), 100))
    offset = max(0, int(offset))

    total = await count_file_writes(db, logical)
    writes = await _fetch_write_rows(db, logical, limit, offset)
    cids = list({w["correlation_id"] for w in writes})

    decisions_by_cid, decision_totals = await _fetch_decisions(db, cids)
    models_by_cid = await _fetch_models(db, cids)
    activity_by_cid, activity_totals = await _fetch_activity(db, cids)

    items = []
    for w in writes:
        cid = w["correlation_id"]
        decisions = decisions_by_cid.get(cid, [])
        models = models_by_cid.get(cid, [])
        items.append(
            {
                **w,
                **_summarize_scope(decisions, models),
                "models": models,
                "decisions": decisions,
                "decision_total": decision_totals.get(cid, 0),
                "activity": activity_by_cid.get(cid, []),
                "activity_total": activity_totals.get(cid, 0),
            }
        )

    return {
        "path": logical,
        "items": items,
        "total": total,
        "has_more": offset + len(items) < total,
    }
