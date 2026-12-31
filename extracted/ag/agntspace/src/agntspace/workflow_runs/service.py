"""Start, list, read, cancel and retry stored workflow runs (WFL1-02).

The one service the route, the command and the agent tools call, so the page,
the command and the agent show the same figures (Rule 20).
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from agntspace.agent.supervisor import RUNNABLE_STEP_KINDS, WorkflowDef
from agntspace.workflow_runs.engine import WorkflowRunEngine
from agntspace.workflow_runs.inputs import Exists, check_inputs
from agntspace.workflow_runs.model import (
    count_steps,
    counted,
    definition_from_dict,
    definition_to_dict,
)
from agntspace.workflow_runs.standing import compact_standing, standing
from agntspace.workflow_runs.store import WorkflowRunStore

log = logging.getLogger(__name__)

_LIST_MAX = 200  # arch:deterministic — page size bound for one list call
_PREVIEW = 500  # arch:deterministic — display bound for a step result in a run's read


_WITHHELD = "[withheld]"
# arch:deterministic — the text fields of a run; ids, states and counts stay.
_RUN_TEXT = ("context", "end_note")  # arch:deterministic — text field names of a run row
_STEP_TEXT = ("result_preview", "note", "detail")  # arch:deterministic — text field names of a step row
_ATTEMPT_TEXT = ("result_preview", "detail")  # arch:deterministic — text field names of an attempt row


def for_model(payload: dict[str, Any], gated: str | None) -> dict[str, Any]:
    """A run or a page of runs as a model may see it.

    While a folder is gated for a cloud model, a run's texts are withheld:
    a step's result, a note or an error can quote whatever its tools read.
    States, ids, labels and counts stay, so "is it done?" still has an answer.
    """
    if not gated:
        return payload

    def one(run: dict[str, Any]) -> dict[str, Any]:
        run = dict(run)
        for key in _RUN_TEXT:
            if run.get(key):
                run[key] = _WITHHELD
        if run.get("inputs"):
            run["inputs"] = {k: _WITHHELD for k in run["inputs"]}
        run["steps"] = [{**s, **{k: _WITHHELD for k in _STEP_TEXT if s.get(k)}} for s in run.get("steps") or []]
        if "attempts" in run:
            run["attempts"] = [{**a, **{k: _WITHHELD for k in _ATTEMPT_TEXT if a.get(k)}} for a in run["attempts"]]
        if "events" in run:
            run["events"] = [{**e, "reason": _WITHHELD if e.get("reason") else "", "data": {}} for e in run["events"]]
        if isinstance(run.get("standing"), dict) and run["standing"].get("steps"):
            run["standing"] = {**run["standing"], "steps": [
                {**s, "failure": {**s["failure"], "detail": _WITHHELD}}
                if isinstance(s.get("failure"), dict) and s["failure"].get("detail") else s
                for s in run["standing"]["steps"]
            ]}
        return run

    out = dict(payload)
    if "run" in out:
        out["run"] = one(out["run"])
    if "items" in out:
        out["items"] = [one(r) for r in out["items"]]
    out["withheld"] = f"Texts of runs are withheld while the folder {gated!r} is gated for a cloud model."
    return out


class RunProblem(Exception):
    """A run could not be started, cancelled or retried, and why.

    ``code`` is stable (the routes map it to a status); ``problems`` names
    every reason at once (Rule 26).
    """

    def __init__(self, code: str, message: str, problems: list[str] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.problems = problems or []


class WorkflowRunService:
    def __init__(
        self,
        *,
        store: WorkflowRunStore,
        engine: WorkflowRunEngine,
        catalog: Any,
        exists: Exists,
        activity: Any = None,
        remediation: Any = None,
        costs: Any = None,
    ) -> None:
        self._store = store
        self._engine = engine
        self._catalog = catalog
        self._exists = exists
        self._activity = activity
        # WFL1-03: a failed step explains itself from the failure catalog
        # (Rule 26) and each step shows what it cost; both optional, so a
        # missing one shows no explanation or no cost rather than a false one.
        self._remediation = remediation
        self._costs = costs

    # ── start ─────────────────────────────────────────────────────────

    async def start(
        self,
        workflow_id: str,
        *,
        inputs: dict[str, Any] | None = None,
        context: str = "",
        started_by: str = "person",
        conversation_id: str = "",
    ) -> dict[str, Any]:
        from agntspace.activity.decisions import new_correlation_id

        wf: WorkflowDef | None = self._catalog.get(workflow_id)
        if wf is None:
            raise RunProblem("unknown_workflow", f"There is no workflow {workflow_id!r}.")
        cannot = [
            f'Step "{s.label}" is of kind "{s.kind}", which a run cannot move on yet.'
            for s in wf.steps if s.kind not in RUNNABLE_STEP_KINDS
        ]
        if cannot:
            raise RunProblem(
                "kind_not_runnable",
                "This workflow has steps a run cannot carry out yet, so it was not started.",
                cannot,
            )
        values, errors = check_inputs(wf, inputs, exists=self._exists)
        if errors:
            raise RunProblem("invalid_inputs", "The inputs were not accepted.", errors)
        project = next((str(values[i.id]) for i in wf.inputs if i.type == "project" and i.id in values), "")
        run_id = f"wfr-{uuid.uuid4().hex[:12]}"
        run = {
            "id": run_id, "workflow_id": wf.id, "workflow_name": wf.name, "definition": definition_to_dict(wf),
            "inputs": values, "context": str(context or "").strip(), "status": "queued",
            "started_by": started_by, "conversation_id": conversation_id, "project": project,
            "correlation_id": new_correlation_id("wf"),
        }
        steps = [{"step_id": s.id, "position": i} for i, s in enumerate(wf.steps)]
        await self._store.create_run(run, steps, event={"what": "started", "who": started_by,
                                                        "data": {"inputs": values}})
        await self._engine.start(run_id)
        return await self.read(run_id)

    # ── reads ─────────────────────────────────────────────────────────

    async def list(
        self, *, workflow_id: str = "", status: str = "", limit: int = 50, offset: int = 0,
    ) -> dict[str, Any]:
        page = await self._store.list_runs(
            workflow_id=workflow_id, status=status, limit=max(1, min(int(limit), _LIST_MAX)),
            offset=max(0, int(offset)),
        )
        page["items"] = [self._summary(item) for item in page["items"]]
        return page

    def _summary(self, run: dict[str, Any]) -> dict[str, Any]:
        wf = self._definition_for(run)
        states = {s["step_id"]: s["state"] for s in run.get("steps") or []}
        out = {k: v for k, v in run.items() if k not in ("steps", "definition")}
        out["counts"] = count_steps(wf, states) if wf is not None else {}
        out["phases"] = [
            {"id": p.id, "label": p.label, "counts": count_steps(wf, states, phase=p.id)}
            for p in wf.phases
        ] if wf is not None else []
        out["steps"] = self._steps(wf, run.get("steps") or []) if wf is not None else []
        out["standing"] = compact_standing(wf, run, run.get("steps") or []) if wf is not None else None
        return out

    async def attention(self) -> dict[str, Any]:
        """What the agent's ambient line shows (WFL1-03): every run still going
        and every run that failed lately (``runs.yaml`` ``ambient``), each with
        its counts and the step it is at, from the same standing as the page.
        ``total`` is the true number of such runs; ``items`` may be fewer."""
        cfg = self._engine.config
        since = (datetime.now(UTC) - timedelta(hours=float(cfg.ambient_failed_hours))).isoformat()
        page = await self._store.attention_runs(failed_since=since, limit=int(cfg.ambient_max_runs))
        items = []
        for run in page["items"]:
            wf = self._definition_for(run)
            if wf is None:
                continue
            items.append({"id": run["id"], "workflow_name": run["workflow_name"], "status": run["status"],
                          **compact_standing(wf, run, run["steps"])})
        return {"items": items, "total": page["total"]}

    def _definition_for(self, run: dict[str, Any]) -> WorkflowDef | None:
        if isinstance(run.get("definition"), dict) and run["definition"]:
            return definition_from_dict(run["definition"])
        return self._catalog.get(run.get("workflow_id", "")) if self._catalog is not None else None

    @staticmethod
    def _steps(wf: WorkflowDef, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        by_id = {s.id: s for s in wf.steps}
        out = []
        for row in rows:
            step = by_id.get(row["step_id"])
            out.append({
                "id": row["step_id"], "label": step.label if step else row["step_id"],
                "kind": step.kind if step else "agent", "phase": step.phase if step else "",
                "agent": step.agent_key if step else "", "counted": counted(step) if step else True,
                "state": row["state"], "turn": row["turn"], "attempts": row["attempts"],
                "reason": row["reason"], "note": row["note"], "started_at": row["started_at"],
                "ended_at": row["ended_at"],
            })
        return out

    async def read(self, run_id: str) -> dict[str, Any]:
        run = await self._store.get_run(run_id)
        if run is None:
            raise RunProblem("unknown_run", f"There is no workflow run {run_id!r}.")
        wf = definition_from_dict(run["definition"])
        attempts = await self._store.attempts(run_id)
        turns = {s["step_id"]: int(s["turn"]) for s in run["steps"]}
        out = self._summary(run)
        for step in out["steps"]:
            mine = [a for a in attempts if a["step_id"] == step["id"] and int(a["turn"]) == turns.get(step["id"])]
            last = mine[-1] if mine else None
            step["result_preview"] = str(last["result"] or "")[:_PREVIEW] if last else ""
            step["cause"] = str(last["cause"] or "") if last else ""
            step["detail"] = str(last["detail"] or "") if last else ""
        out["attempts"] = [
            {k: v for k, v in a.items() if k != "result"} | {"result_preview": str(a["result"] or "")[:_PREVIEW]}
            for a in attempts
        ]
        out["events"] = await self._store.events(run_id)
        out["artifacts"] = await self._store.artifacts(run_id)
        out["standing"] = standing(
            wf, run, run["steps"], attempts=attempts, cost_by_step=await self._step_costs(run_id),
            catalog=self._remediation,
        )
        return out

    async def _step_costs(self, run_id: str) -> dict[str, float] | None:
        """What each step cost, or None when it cannot be read (the page then
        shows no cost rather than a false zero)."""
        if self._costs is None:
            return None
        try:
            return await self._costs.get_run_step_costs(run_id)
        except Exception:  # noqa: BLE001 — a cost read must never break reading a run
            log.debug("workflow run cost read failed", exc_info=True)
            return None

    # ── cancel and retry ──────────────────────────────────────────────

    async def cancel(self, run_id: str, *, who: str = "person") -> dict[str, Any]:
        if await self._store.get_run(run_id) is None:
            raise RunProblem("unknown_run", f"There is no workflow run {run_id!r}.")
        outcome = await self._engine.cancel(run_id, who=who)
        if outcome.get("refused"):
            raise RunProblem("not_cancellable", f"The run cannot be cancelled: {outcome['refused']}.")
        run = await self.read(run_id)
        return {**run, "cancelling": bool(outcome.get("cancelling"))}

    async def retry(self, run_id: str, *, step_id: str = "", who: str = "person") -> dict[str, Any]:
        if await self._store.get_run(run_id) is None:
            raise RunProblem("unknown_run", f"There is no workflow run {run_id!r}.")
        outcome = await self._engine.retry(run_id, step_id=step_id, who=who)
        if outcome.get("refused"):
            raise RunProblem("not_retryable", f"The run cannot be retried: {outcome['refused']}.")
        run = await self.read(run_id)
        return {**run, "retried_from": outcome["step_id"]}
