"""Measured whole-task model evaluation for Jev and manual routing.

This module never invokes a model.  It stores a predeclared scoring rubric and
bounded, identifiers-only outcome measurements supplied by the execution path.
Reports therefore compare observed work rather than turning current pricing
into a quality claim or starting a hidden paid benchmark.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import aiosqlite

OutcomeRole = Literal["candidate", "native_baseline", "user_baseline"]
OutcomeStatus = Literal["accepted", "failed"]
CostBasis = Literal["actual", "estimated", "unavailable"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS model_evaluation_rubrics (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    dimensions_json TEXT NOT NULL,
    acceptance_threshold REAL NOT NULL,
    quality_regression_margin REAL NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_evaluation_outcomes (
    id TEXT PRIMARY KEY,
    comparison_id TEXT NOT NULL,
    task_class TEXT NOT NULL,
    scope_id TEXT NOT NULL,
    rubric_id TEXT NOT NULL,
    role TEXT NOT NULL,
    target_id TEXT NOT NULL,
    model TEXT NOT NULL,
    execution_location TEXT NOT NULL,
    status TEXT NOT NULL,
    quality_score REAL,
    latency_ms INTEGER NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd REAL,
    cost_basis TEXT NOT NULL,
    correction_count INTEGER NOT NULL,
    local_limitation TEXT NOT NULL,
    calls_json TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    FOREIGN KEY (rubric_id) REFERENCES model_evaluation_rubrics(id)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_model_eval_comparison_role
    ON model_evaluation_outcomes(comparison_id, role);
CREATE INDEX IF NOT EXISTS idx_model_eval_scope_time
    ON model_evaluation_outcomes(scope_id, recorded_at);
"""


def _now() -> datetime:
    return datetime.now(UTC)


def _bounded_text(value: str, *, field: str, maximum: int = 160) -> str:
    clean = str(value or "").strip()
    if not clean or len(clean) > maximum:
        raise ValueError(f"{field} must contain 1-{maximum} characters")
    return clean


def _nonnegative(value: int | None, field: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a non-negative integer or null")
    return value


class ModelEvaluationService:
    """Durable outcome ledger plus a scoped, invalidated report cache."""

    def __init__(self, db: aiosqlite.Connection, *, db_read: aiosqlite.Connection | None = None) -> None:
        self._db = db
        self._db_read = db_read or db
        self._lock = asyncio.Lock()
        self._scope_versions: defaultdict[str, int] = defaultdict(int)
        self._report_cache: dict[tuple[str, int, int], dict[str, Any]] = {}

    async def init_schema(self) -> None:
        await self._db.executescript(_SCHEMA)
        await self._db.commit()

    async def create_rubric(
        self,
        *,
        name: str,
        dimensions: list[str],
        acceptance_threshold: float,
        quality_regression_margin: float,
    ) -> dict[str, Any]:
        rubric_name = _bounded_text(name, field="name", maximum=80)
        normalized = [_bounded_text(item, field="dimension", maximum=80) for item in dimensions]
        if not normalized or len(normalized) > 12 or len(set(normalized)) != len(normalized):
            raise ValueError("dimensions must contain 1-12 unique labels")
        if not 0 <= acceptance_threshold <= 100:
            raise ValueError("acceptance_threshold must be between 0 and 100")
        if not 0 <= quality_regression_margin <= 100:
            raise ValueError("quality_regression_margin must be between 0 and 100")
        row = {
            "id": f"rubric-{uuid.uuid4().hex}",
            "name": rubric_name,
            "dimensions": normalized,
            "acceptance_threshold": float(acceptance_threshold),
            "quality_regression_margin": float(quality_regression_margin),
            "created_at": _now().isoformat(),
        }
        async with self._lock:
            await self._db.execute(
                "INSERT INTO model_evaluation_rubrics VALUES (?, ?, ?, ?, ?, ?)",
                (row["id"], row["name"], json.dumps(normalized), row["acceptance_threshold"], row["quality_regression_margin"], row["created_at"]),
            )
            await self._db.commit()
        return row

    async def record_outcome(
        self,
        *,
        comparison_id: str,
        task_class: str,
        scope_id: str,
        rubric_id: str,
        role: OutcomeRole,
        target_id: str,
        model: str,
        execution_location: str,
        status: OutcomeStatus,
        quality_score: float | None,
        latency_ms: int,
        input_tokens: int | None,
        output_tokens: int | None,
        cost_usd: float | None,
        cost_basis: CostBasis,
        correction_count: int,
        local_limitation: str = "",
        calls: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        comparison_id = _bounded_text(comparison_id, field="comparison_id")
        task_class = _bounded_text(task_class, field="task_class", maximum=80)
        scope_id = _bounded_text(scope_id, field="scope_id")
        rubric_id = _bounded_text(rubric_id, field="rubric_id")
        target_id = _bounded_text(target_id, field="target_id")
        model = _bounded_text(model, field="model")
        execution_location = _bounded_text(execution_location, field="execution_location", maximum=40)
        if role not in ("candidate", "native_baseline", "user_baseline"):
            raise ValueError("invalid role")
        if status not in ("accepted", "failed"):
            raise ValueError("invalid status")
        if quality_score is not None and not 0 <= quality_score <= 100:
            raise ValueError("quality_score must be between 0 and 100 or null")
        latency_ms = _nonnegative(latency_ms, "latency_ms") or 0
        input_tokens = _nonnegative(input_tokens, "input_tokens")
        output_tokens = _nonnegative(output_tokens, "output_tokens")
        correction_count = _nonnegative(correction_count, "correction_count") or 0
        if cost_basis not in ("actual", "estimated", "unavailable"):
            raise ValueError("invalid cost_basis")
        if cost_basis == "unavailable" and cost_usd is not None:
            raise ValueError("unavailable cost must stay null")
        if cost_basis != "unavailable" and (cost_usd is None or cost_usd < 0):
            raise ValueError("actual or estimated cost must be non-negative")
        if len(local_limitation) > 240:
            raise ValueError("local_limitation must contain at most 240 characters")

        normalized_calls: list[dict[str, Any]] = []
        for call in calls or []:
            if len(normalized_calls) >= 32:
                raise ValueError("calls is limited to 32 constituent calls")
            kind = _bounded_text(str(call.get("kind", "")), field="call kind", maximum=40)
            if kind not in {"classifier", "inference", "retry", "summary", "verifier"}:
                raise ValueError(f"unsupported call kind: {kind}")
            basis = str(call.get("cost_basis", "unavailable"))
            amount = call.get("cost_usd")
            if basis not in ("actual", "estimated", "unavailable"):
                raise ValueError("invalid constituent cost_basis")
            if basis == "unavailable" and amount is not None:
                raise ValueError("unavailable constituent cost must stay null")
            if basis != "unavailable" and (
                not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount < 0
            ):
                raise ValueError("actual or estimated constituent cost must be non-negative")
            normalized_calls.append({
                "kind": kind,
                "latency_ms": _nonnegative(call.get("latency_ms"), "call latency_ms") or 0,
                "input_tokens": _nonnegative(call.get("input_tokens"), "call input_tokens"),
                "output_tokens": _nonnegative(call.get("output_tokens"), "call output_tokens"),
                "cost_usd": amount,
                "cost_basis": basis,
            })

        cursor = await self._db_read.execute(
            "SELECT created_at FROM model_evaluation_rubrics WHERE id = ?", (rubric_id,),
        )
        rubric = await cursor.fetchone()
        if rubric is None:
            raise ValueError("rubric_not_found: create the rubric before recording outcomes")
        recorded_at = _now().isoformat()
        row_id = f"outcome-{uuid.uuid4().hex}"
        async with self._lock:
            await self._db.execute(
                "INSERT INTO model_evaluation_outcomes VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (row_id, comparison_id, task_class, scope_id, rubric_id, role, target_id, model,
                 execution_location, status, quality_score, latency_ms, input_tokens, output_tokens,
                 cost_usd, cost_basis, correction_count, local_limitation.strip(),
                 json.dumps(normalized_calls, separators=(",", ":")), recorded_at),
            )
            await self._db.commit()
            self._scope_versions[scope_id] += 1
            for key in [key for key in self._report_cache if key[0] == scope_id]:
                self._report_cache.pop(key, None)
        return {"id": row_id, "recorded_at": recorded_at, "rubric_predeclared": rubric[0] <= recorded_at}

    async def report(self, *, scope_id: str = "global", days: int = 30) -> dict[str, Any]:
        scope_id = _bounded_text(scope_id, field="scope_id")
        days = max(1, min(int(days), 366))
        cache_key = (scope_id, days, self._scope_versions[scope_id])
        cached = self._report_cache.get(cache_key)
        if cached is not None:
            return cached
        since = (_now() - timedelta(days=days)).isoformat()
        cursor = await self._db_read.execute(
            "SELECT o.comparison_id, o.task_class, o.rubric_id, o.role, o.target_id, o.model, "
            "o.execution_location, o.status, o.quality_score, o.latency_ms, o.input_tokens, "
            "o.output_tokens, o.cost_usd, o.cost_basis, o.correction_count, o.local_limitation, "
            "o.calls_json, r.acceptance_threshold, r.quality_regression_margin "
            "FROM model_evaluation_outcomes o JOIN model_evaluation_rubrics r ON r.id = o.rubric_id "
            "WHERE o.scope_id = ? AND o.recorded_at >= ? ORDER BY o.recorded_at",
            (scope_id, since),
        )
        rows = await cursor.fetchall()
        report = self._build_report(scope_id, days, rows)
        self._report_cache[cache_key] = report
        return report

    @staticmethod
    def _build_report(scope_id: str, days: int, rows: list[Any]) -> dict[str, Any]:
        groups: defaultdict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
        targets: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
        call_totals = {kind: {"calls": 0, "latency_ms": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "priced_calls": 0}
                       for kind in ("classifier", "inference", "retry", "summary", "verifier")}
        limitations: defaultdict[str, int] = defaultdict(int)
        for raw in rows:
            item = {
                "comparison_id": raw[0], "task_class": raw[1], "rubric_id": raw[2], "role": raw[3],
                "target_id": raw[4], "model": raw[5], "execution_location": raw[6], "status": raw[7],
                "quality_score": raw[8], "latency_ms": raw[9], "input_tokens": raw[10],
                "output_tokens": raw[11], "cost_usd": raw[12], "cost_basis": raw[13],
                "correction_count": raw[14], "local_limitation": raw[15], "calls": json.loads(raw[16]),
                "acceptance_threshold": raw[17], "regression_margin": raw[18],
            }
            groups[item["comparison_id"]][item["role"]] = item
            targets[item["target_id"]].append(item)
            if item["local_limitation"]:
                limitations[item["local_limitation"]] += 1
            for call in item["calls"]:
                bucket = call_totals[call["kind"]]
                bucket["calls"] += 1
                bucket["latency_ms"] += call["latency_ms"]
                bucket["input_tokens"] += call["input_tokens"] or 0
                bucket["output_tokens"] += call["output_tokens"] or 0
                if call["cost_usd"] is not None:
                    bucket["cost_usd"] += call["cost_usd"]
                    bucket["priced_calls"] += 1

        comparisons: list[dict[str, Any]] = []
        for comparison_id, group in groups.items():
            candidate = group.get("candidate")
            baseline = group.get("user_baseline") or group.get("native_baseline")
            if not candidate or not baseline:
                continue
            quality_delta = None
            if candidate["quality_score"] is not None and baseline["quality_score"] is not None:
                quality_delta = round(candidate["quality_score"] - baseline["quality_score"], 3)
            cost_delta = None
            if candidate["cost_usd"] is not None and baseline["cost_usd"] is not None:
                cost_delta = round(candidate["cost_usd"] - baseline["cost_usd"], 8)
            candidate_tokens = None if candidate["input_tokens"] is None or candidate["output_tokens"] is None else candidate["input_tokens"] + candidate["output_tokens"]
            baseline_tokens = None if baseline["input_tokens"] is None or baseline["output_tokens"] is None else baseline["input_tokens"] + baseline["output_tokens"]
            token_delta = None if candidate_tokens is None or baseline_tokens is None else candidate_tokens - baseline_tokens
            regression = (
                candidate["status"] == "failed" and baseline["status"] == "accepted"
            ) or (quality_delta is not None and quality_delta < -candidate["regression_margin"])
            cheaper = cost_delta is not None and cost_delta < 0
            if cost_delta is None:
                cost_comparison_basis = "unavailable"
            elif candidate["cost_basis"] == baseline["cost_basis"] == "actual":
                cost_comparison_basis = "actual"
            else:
                cost_comparison_basis = "estimated"
            comparisons.append({
                "comparison_id": comparison_id,
                "task_class": candidate["task_class"],
                "candidate_target_id": candidate["target_id"],
                "baseline_target_id": baseline["target_id"],
                "baseline_role": baseline["role"],
                "candidate_status": candidate["status"],
                "baseline_status": baseline["status"],
                "quality_delta": quality_delta,
                "quality_regression": regression,
                "cost_delta_usd": cost_delta,
                "cost_comparison_basis": cost_comparison_basis,
                "token_delta": token_delta,
                "token_savings_observed": token_delta is not None and token_delta < 0,
                "cheap_but_worse": cheaper and regression,
                "corrections": candidate["correction_count"],
            })

        target_rows: list[dict[str, Any]] = []
        for target_id, values in targets.items():
            scores = [item["quality_score"] for item in values if item["quality_score"] is not None]
            costs = [item["cost_usd"] for item in values if item["cost_usd"] is not None]
            tokens = [item["input_tokens"] + item["output_tokens"] for item in values if item["input_tokens"] is not None and item["output_tokens"] is not None]
            target_rows.append({
                "target_id": target_id,
                "model": values[-1]["model"],
                "execution_location": values[-1]["execution_location"],
                "outcomes": len(values),
                "accepted": sum(item["status"] == "accepted" for item in values),
                "failed": sum(item["status"] == "failed" for item in values),
                "corrections": sum(item["correction_count"] for item in values),
                "quality_average": round(sum(scores) / len(scores), 2) if scores else None,
                "latency_average_ms": round(sum(item["latency_ms"] for item in values) / len(values)),
                "tokens_average": round(sum(tokens) / len(tokens)) if tokens else None,
                "cost_average_usd": round(sum(costs) / len(costs), 8) if costs else None,
                "cost_basis_counts": {basis: sum(item["cost_basis"] == basis for item in values) for basis in ("actual", "estimated", "unavailable")},
                "quality_floor_violations": sum(item["quality_score"] is not None and item["quality_score"] < item["acceptance_threshold"] for item in values),
            })

        return {
            "scope_id": scope_id,
            "days": days,
            "generated_at": _now().isoformat(),
            "measurement_policy": {
                "invokes_models": False,
                "costs_are_observed_or_explicit_estimates": True,
                "lower_price_does_not_imply_token_savings": True,
                "failed_tasks_and_corrections_included": True,
            },
            "outcomes": len(rows),
            "complete_comparisons": len(comparisons),
            "accepted_comparisons": sum(item["candidate_status"] == "accepted" and item["baseline_status"] == "accepted" for item in comparisons),
            "quality_regressions": sum(item["quality_regression"] for item in comparisons),
            "cheap_but_worse": sum(item["cheap_but_worse"] for item in comparisons),
            "targets": sorted(target_rows, key=lambda item: item["target_id"]),
            "comparisons": comparisons,
            "constituent_calls": call_totals,
            "local_limitations": [{"reason": reason, "outcomes": count} for reason, count in sorted(limitations.items())],
            "empty_reason": "not_enough_accepted_comparisons" if not any(item["candidate_status"] == "accepted" and item["baseline_status"] == "accepted" for item in comparisons) else "",
        }


__all__ = ["ModelEvaluationService"]
