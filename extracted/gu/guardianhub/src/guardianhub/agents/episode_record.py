"""
Episode record: what one mission did and established, as a typed record (the after-action report), instead of a
paragraph that later runs take apart with regular expressions.

    StepRecord     a plan step: performed or not, attained, its normalized outcome role and reason
    ChangeRecord   a change a step applied (or was meant to), and whether the checks after it found the problem gone
    EpisodeRecord  the mission: who, what, where, its finding (fault_memory.Finding), steps, changes, checks, score,
                   and the debrief's narrative for people

Built domain-free from the AAR contract (execution_data carries every step's data["outcome"]: guardianhub.agents.
outcome), stored in the vector `episodes` collection as:

    text      search_text(): short, deterministic, made from the fields (what was wrong, where, how it ended)
    metadata  flat fields to filter on (session_id, lineage_key, template_id, namespace, workload, success_score,
              outcome, found ...) plus `record`: the whole record as JSON, read back with from_vector()

Episodes written before this module have no `record`: from_vector() returns a legacy record with what the old text
and metadata hold (legacy=True), so readers handle both without parsing text themselves.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from guardianhub import get_logger
from guardianhub.agents.fault_memory import Finding
from guardianhub.agents.outcome import CHANGE, CHECK, FINDING, checks_state, outcome_of

logger = get_logger(__name__)

SCHEMA = "episode/v1"
Outcome = Literal["resolved", "diagnosed", "unresolved", "failed", "no_evidence"]


def _line(text: Any, limit: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


_STEP_PREFIX = re.compile(r"^step_\d+_(phase_\d+_)?")


def tool_of(step_id: Optional[str], tool_name: Optional[str] = None) -> str:
    return tool_name or _STEP_PREFIX.sub("", str(step_id or "step"))


class StepRecord(BaseModel):
    step_id: str
    tool: str
    performed: bool = True
    attained: Optional[bool] = None
    status: Optional[str] = None               # the agent's own status for the step (FOUND, STILL_LOGGED ...)
    role: Optional[Literal["check", "finding", "change"]] = None
    present: Optional[bool] = None             # check: was the problem there
    reason: str = ""


class ChangeRecord(BaseModel):
    action: str
    applied: bool
    worked: Optional[bool] = None              # the checks after it: problem gone (True), still there (False)


class EpisodeRecord(BaseModel):
    schema_version: str = Field(SCHEMA, alias="schema")
    session_id: str
    agent: str = ""
    tenant_id: Optional[str] = None
    template_id: Optional[str] = None
    lineage_key: Optional[str] = None
    fingerprint: Optional[str] = None
    namespace: Optional[str] = None
    workload: Optional[str] = None
    target: Optional[str] = None               # the pod / record / mailbox the mission acted on
    objective: str = ""
    outcome: Outcome = "unresolved"
    success_score: float = 0.0
    finding: Optional[Finding] = None
    hypothesis: Optional[str] = None           # an unverified cause from planning (log text), kept apart
    steps: List[StepRecord] = Field(default_factory=list)
    changes: List[ChangeRecord] = Field(default_factory=list)
    checks_state: Optional[str] = None         # across the run's checks: present / absent / unknown
    summary: str = ""                          # the debrief's narrative, for people: never parsed
    extra: Dict[str, str] = Field(default_factory=dict)   # agent-specific scalars (fault vector, evidence count)
    at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    legacy: bool = False                       # read from an episode written before records existed

    model_config = {"populate_by_name": True}

    @property
    def performed(self) -> List[str]:
        return [s.tool for s in self.steps if s.performed and s.attained]

    @property
    def not_performed(self) -> List[str]:
        return [s.tool for s in self.steps if not s.performed]

    @property
    def diagnosis(self) -> Optional[str]:
        return self.finding.cause if self.finding and self.finding.cause else None

    def search_text(self) -> str:
        """What the vector index embeds: short and made from fields, so similar faults land near each other."""
        where = "/".join(x for x in (self.namespace, self.workload) if x) or (self.target or "")
        if self.finding and self.finding.found:
            cause = f"cause: {self.finding.cause} ({self.finding.location}" + \
                    (f", {self.finding.component}" if self.finding.component else "") + ")"
        else:
            cause = f"no cause established ({self.finding.status if self.finding else 'not investigated'})"
        objective = _line(self.objective, 300)
        return _line(f"{where + ': ' if where else ''}{objective}. {cause}. Outcome: {self.outcome}.", 1500)

    def to_vector_metadata(self) -> Dict[str, Any]:
        meta = {
            "type": "episode", "schema": SCHEMA, "agent": self.agent, "session_id": self.session_id,
            "tenant_id": self.tenant_id or "", "template_id": self.template_id or "",
            "lineage_key": self.lineage_key or "", "fingerprint": self.fingerprint or "",
            "namespace": self.namespace or "", "workload": self.workload or "", "target_pod": self.target or "",
            "success_score": str(self.success_score), "outcome": self.outcome,
            "found": str(bool(self.finding and self.finding.found)).lower(),
            # SDK history lists episodes' aha_moment as lessons: the established cause, or nothing
            "aha_moment": (self.diagnosis or "")[:500] if self.finding and self.finding.found else "",
            "record": self.model_dump_json(by_alias=True, exclude={"legacy"}),
        }
        return {k: v for k, v in meta.items() if v not in (None, "")}

    @classmethod
    def from_vector(cls, content: Optional[str], metadata: Optional[Dict[str, Any]]) -> "EpisodeRecord":
        meta = metadata or {}
        raw = meta.get("record")
        if raw:
            try:
                return cls.model_validate_json(raw) if isinstance(raw, str) else cls.model_validate(raw)
            except Exception as e:
                logger.debug(f"[EPISODE] record not readable, reading as legacy: {e}")
        return cls._legacy(content or "", meta)

    @classmethod
    def _legacy(cls, text: str, meta: Dict[str, Any]) -> "EpisodeRecord":
        """An episode written as text (before records): what its metadata and its known phrases hold."""
        diag = re.search(r"Diagnosis[^:\n]{0,60}:\s*([^\n|]+)", text)
        done = re.search(r"Steps performed:\s*([^.|\n]+)", text)
        not_done = re.search(r"Steps not performed:\s*([^.|\n]+)", text)
        split = lambda m: [tool_of(s.strip()) for s in m.group(1).split(",") if s.strip() and s.strip() != "none"] \
            if m else []
        try:
            score = float(meta.get("success_score"))
        except (TypeError, ValueError):
            score = 0.0
        sid = str(meta.get("session_id") or meta.get("original_doc_id") or "unknown")
        cause = (diag.group(1).strip() if diag else None) or meta.get("aha_moment") or None
        if cause in ("none",):
            cause = None
        finding = Finding(session_id=sid, status="FOUND" if cause else "UNKNOWN", cause=_line(cause, 600)) \
            if cause else None
        steps = [StepRecord(step_id=t, tool=t, performed=True, attained=True) for t in split(done)] + \
                [StepRecord(step_id=t, tool=t, performed=False) for t in split(not_done)]
        return cls(session_id=sid, agent=str(meta.get("agent") or ""), template_id=meta.get("template_id") or None,
                   lineage_key=meta.get("lineage_key") or None, tenant_id=meta.get("tenant_id") or None,
                   namespace=meta.get("namespace") or None, target=meta.get("target_pod") or None,
                   # the workload behind the pod, so a legacy episode links to its component in the graph
                   workload=re.sub(r"-[a-z0-9]{8,10}-[a-z0-9]{5}$", "", str(meta.get("target_pod") or "")) or None,
                   success_score=score, outcome="resolved" if score >= 0.7 else "unresolved", finding=finding,
                   steps=steps, summary=_line(text, 2000), at=str(meta.get("ingested_at") or ""), legacy=True)


def _finding_from(report: Any, session_id: str) -> Optional[Finding]:
    """The step's finding: its investigation fields when it has them, else its normalized outcome."""
    data = _get(report, "data") or {}
    data = data if isinstance(data, dict) else {}
    if data.get("status") and (data.get("root_cause") or data.get("evidence")):
        f = Finding.from_investigation(data, session_id)
        if f:
            return f
    o = outcome_of(report)
    if not o or o.get("role") != FINDING:
        return None
    return Finding(session_id=session_id, status="FOUND" if o.get("found") else "INCONCLUSIVE",
                   cause=_line(o.get("cause"), 600), location=str(o.get("location") or "unknown").lower(),
                   component=_line(o.get("component"), 200), anchor=o.get("anchor"),
                   next_step=_line(o.get("next_step"), 400),
                   graph_verified=o.get("verified"))


def build_episode(aar: Dict[str, Any], **override: Any) -> EpisodeRecord:
    """An EpisodeRecord from the AAR contract (AfterActionReport.model_dump()): steps, the run's finding (the first
    step that found a cause, else the first finding), changes and whether the checks after them found the problem
    gone. Agent-specific fields (namespace, workload, target, hypothesis, extra ...) come in through `override`."""
    reports = list(aar.get("execution_data") or [])
    meta = aar.get("metadata") or {}
    dna = meta.get("mission_dna") or {}
    session_id = str(aar.get("session_id") or aar.get("mission_id") or "unknown")
    steps, changes, outcomes, findings = [], [], [], []
    for r in reports:
        if not isinstance(r, dict) or not r.get("step_id"):
            continue
        data = r.get("data") if isinstance(r.get("data"), dict) else {}
        o = outcome_of(r)
        outcomes.append(o)
        performed = not (data.get("status") == "NOT_IMPLEMENTED" or data.get("performed") is False)
        steps.append(StepRecord(step_id=str(r["step_id"]), tool=tool_of(r["step_id"], r.get("tool_name")),
                                performed=performed, attained=r.get("attained"), status=data.get("status"),
                                role=(o or {}).get("role"), present=(o or {}).get("present"),
                                reason=_line(data.get("reason"), 300)))
        f = _finding_from(r, session_id)
        if f:
            findings.append(f)
        if o and o.get("role") == CHANGE:
            changes.append(ChangeRecord(action=str(o.get("action") or tool_of(r["step_id"], r.get("tool_name"))),
                                        applied=bool(o.get("applied"))))
    state = checks_state(o for o in outcomes if o and o.get("role") == CHECK)
    worked = {"absent": True, "present": False}.get(state or "")
    for c in changes:
        if c.applied:
            c.worked = worked
    finding = next((f for f in findings if f.found), findings[0] if findings else None)
    score = float(aar.get("success_score") or 0.0)
    if any(c.applied and c.worked for c in changes) or (score >= 0.999 and state == "absent"):
        outcome = "resolved"
    elif finding and finding.found:
        outcome = "diagnosed"
    elif any(s.performed for s in steps):
        outcome = "unresolved"
    else:
        outcome = "failed"
    record = EpisodeRecord(
        session_id=session_id, agent=str(aar.get("agent_name") or ""),
        tenant_id=meta.get("tenant_id") or dna.get("tenant_id"),
        template_id=aar.get("template_id") or dna.get("template_id"),
        lineage_key=dna.get("lineage_key") or meta.get("lineage_key"),
        fingerprint=meta.get("fingerprint"), objective=_line(aar.get("sub_objective") or meta.get("sub_objective")
                                                             or aar.get("summary_brief"), 500),
        outcome=outcome, success_score=score, finding=finding, steps=steps, changes=changes, checks_state=state,
        summary=_line(aar.get("summary_brief"), 2000))
    return record.model_copy(update={k: v for k, v in override.items() if v is not None})
