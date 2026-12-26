"""
Fault memory: what earlier runs of the same fault established, as typed records that code selects from, instead of
paragraphs a prompt has to re-read.

    Evidence     a command and what its output showed
    Finding      one investigation's answer (status, cause, where, anchor, confidence, evidence, next step)
    Attempt      one earlier run: how the mission ended, Sutram's verdict, and its finding
    Lesson       a DIAGNOSIS lesson from the graph: active (confirmed by >= 2 runs) or candidate (seen once)
    FaultMemory  all of it for one fault line (lineage), with select() to pick what a run needs and render()
                 to put the selection into a prompt within a size budget

Sources are structured already: the mission ledger keeps every run's investigation as JSON (step `diagnosis`) and
Sutram's verdict (step `mission_verdict`), keyed by the mission's lineage_key; lessons are graph nodes with
fields. load_fault_memory() reads them; nothing here parses English.

    memory = await load_fault_memory(tenant_id, lineage_key, fingerprint=fp, exclude_session=session_id,
                                     lessons=await episodes.get_lessons(template_id, fp, include_candidates=True))
    text = memory.select(attempts=3).render(max_chars=3500)
"""
from __future__ import annotations

import asyncio
import datetime
from typing import Any, Dict, Iterable, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field

from guardianhub import get_logger

logger = get_logger(__name__)

FOUND_STATUSES = ("FOUND", "CAUSE_STILL_CONFIGURED")
UNRESOLVED_VERDICTS = ("PERSISTS", "INCONCLUSIVE")


def _line(text: Any, limit: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


class Evidence(BaseModel):
    command: str
    observation: str = ""


class MemoryCheck(BaseModel):
    """The investigator's verdict on one point of the memory it was given (aiops memory_check)."""
    point: str
    holds: Optional[bool] = None             # None: it could not tell
    evidence: Optional[str] = None


class Finding(BaseModel):
    """One investigation's answer, as the investigator returned it (aiops AIOPS_INVESTIGATION_RESULT)."""
    session_id: str
    at: Optional[str] = None
    status: str = "UNKNOWN"
    cause: str = ""
    location: str = "unknown"
    component: str = ""
    anchor: Optional[str] = None
    confidence: float = 0.0
    evidence: List[Evidence] = Field(default_factory=list)
    next_step: str = ""
    commands: List[str] = Field(default_factory=list)
    graph_verified: Optional[bool] = None
    # False: the cause does not explain the error the mission started from (aiops _explains_error); like a
    # contradicted finding it is the agent's answer, never reused, re-checked as known or made a lesson
    explains_error: Optional[bool] = None
    workload: Optional[str] = None             # what the investigation was about (aiops: the workload and namespace)
    namespace: Optional[str] = None
    # how the run reached it: full (investigated), verify (re-checked an earlier finding), reuse (took an earlier
    # finding without investigating), unverified (a re-check that did not answer; the earlier finding stands)
    mode: Optional[str] = None
    based_on: Optional[str] = None             # the earlier run whose finding was reused or re-checked
    checks: List[MemoryCheck] = Field(default_factory=list)

    @property
    def found(self) -> bool:
        return (self.status.upper() in FOUND_STATUSES and bool(self.cause) and self.graph_verified is not False
                and self.explains_error is not False)

    @classmethod
    def from_investigation(cls, data: Optional[Dict[str, Any]], session_id: str,
                           at: Optional[str] = None) -> Optional["Finding"]:
        if not isinstance(data, dict) or not data.get("status"):
            return None
        try:
            confidence = float(data.get("confidence") or 0.0)
        except (TypeError, ValueError):
            confidence = 0.0
        evidence = [Evidence(command=_line(e.get("command"), 300), observation=_line(e.get("finding"), 400))
                    for e in data.get("evidence") or [] if isinstance(e, dict) and e.get("command")]
        checks = [MemoryCheck(point=_line(c.get("point"), 200), holds=c.get("holds") if isinstance(c.get("holds"), bool) else None,
                              evidence=_line(c.get("evidence"), 300) or None)
                  for c in data.get("memory_check") or [] if isinstance(c, dict) and c.get("point")]
        # a reused finding keeps the time it was found: dated by the reusing run, every reuse made it look new and
        # reuse could chain on past its window
        when = data.get("reused_finding_at") or data.get("at") or at
        return cls(session_id=session_id, at=when, status=str(data["status"]).upper(),
                   cause=_line(data.get("root_cause") or data.get("reason"), 600),
                   location=str(data.get("fault_location") or "unknown").lower(),
                   component=_line(data.get("suspected_component"), 200), anchor=data.get("anchor") or None,
                   confidence=max(0.0, min(confidence, 1.0)), evidence=evidence,
                   next_step=_line(data.get("recommended_next_step"), 400),
                   commands=[_line(c, 300) for c in data.get("commands_run") or []][:30],
                   graph_verified=data.get("graph_verified"), explains_error=data.get("explains_error"),
                   workload=data.get("workload") or None, namespace=data.get("namespace") or None,
                   mode=data.get("investigation_mode") or None,
                   based_on=data.get("reused_from") or data.get("verified_from") or None, checks=checks)


def _when(text: Optional[str]) -> Optional[datetime.datetime]:
    try:
        t = datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def _mission_key(session_id: Optional[str]) -> str:
    import re
    return re.sub(r"-R\d+$", "", str(session_id or ""))


def _same_target(attempt: "Attempt", workload: Optional[str], namespace: Optional[str],
                 session_id: Optional[str]) -> bool:
    if not workload:
        return True
    f = attempt.finding
    if f is not None and f.workload:
        return f.workload == workload and (not namespace or not f.namespace or f.namespace == namespace)
    return bool(session_id) and _mission_key(attempt.session_id) == _mission_key(session_id)


class Attempt(BaseModel):
    """One earlier run of the fault."""
    session_id: str
    at: Optional[str] = None
    status: str = "UNKNOWN"                  # the mission's close: COMPLETED, PARTIAL, FAILED ...
    verdict: Optional[str] = None            # Sutram's: RESOLVED, PERSISTS, INCONCLUSIVE
    outcome: str = ""                        # the mission's closing note
    finding: Optional[Finding] = None

    @property
    def unresolved(self) -> bool:
        return (self.verdict or "").upper() in UNRESOLVED_VERDICTS or self.status.upper() in ("FAILED", "PARTIAL")


class Lesson(BaseModel):
    bullet_id: str
    lineage_key: Optional[str] = None       # the mission line that learned it (for a related lesson: another one)
    entity: Optional[str] = None            # 'namespace/workload' it is about (lessons.entity_key)
    status: Literal["active", "candidate"] = "active"
    content: str
    location: Optional[str] = None
    component: Optional[str] = None
    anchor: Optional[str] = None
    corroborations: int = 0
    helpful: int = 0
    harmful: int = 0
    tried: Optional[str] = None

    @classmethod
    def from_bullet(cls, row: Dict[str, Any]) -> Optional["Lesson"]:
        if not isinstance(row, dict) or not row.get("bullet_id") or not row.get("content"):
            return None
        status = str(row.get("status") or "active").lower()
        if status not in ("active", "candidate"):
            return None                       # rejected and refuted lessons never reach a run
        from guardianhub.agents.lessons import entity_key
        return cls(bullet_id=row["bullet_id"], status=status, content=_line(row["content"], 600),
                   lineage_key=row.get("lineage_key"), entity=row.get("entity") or entity_key(row.get("anchor")),
                   location=row.get("fault_location") or row.get("location"), component=row.get("component"),
                   anchor=row.get("anchor"), corroborations=int(row.get("corroborations") or 0),
                   helpful=int(row.get("helpful") or 0), harmful=int(row.get("harmful") or 0),
                   tried=row.get("tried"))


class FaultMemory(BaseModel):
    lineage_key: Optional[str] = None
    fingerprint: Optional[str] = None
    template_id: Optional[str] = None
    attempts: List[Attempt] = Field(default_factory=list)      # newest first
    lessons: List[Lesson] = Field(default_factory=list)
    # lessons other mission lines (any agent) learned about the entities this one is about: its target and what its
    # own findings were anchored on (EpisodicManager.get_lessons_about)
    related: List[Lesson] = Field(default_factory=list)
    # how each related entity stands to this run's target in the dependency graph ('a dependency seen failing now',
    # 'a caller failing on it'), when the graph put it there
    relations: Dict[str, str] = Field(default_factory=dict)
    total_attempts: int = 0                                     # before select() trimmed them

    @property
    def unresolved_streak(self) -> int:
        n = 0
        for a in self.attempts:
            if not a.unresolved:
                break
            n += 1
        return n

    @property
    def empty(self) -> bool:
        return not self.attempts and not self.lessons and not self.related

    def entities(self, target: Optional[str] = None, neighbours: Optional[Iterable[str]] = None) -> List[str]:
        """What this fault line is about, for related lessons: the target ('namespace/workload'), the entities its
        findings and lessons were anchored on (A63D5CE9: temporal-matching, and postgres-db its cause), then the
        target's neighbours in the dependency graph (graph nodes, any naming)."""
        from guardianhub.agents.lessons import entity_key
        seen: List[str] = []
        for e in [entity_key(target)] + [entity_key(a.finding.anchor) for a in self.attempts if a.finding] + \
                 [l.entity for l in self.lessons] + [entity_key(n) for n in neighbours or []]:
            if e and e not in seen:
                seen.append(e)
        return seen

    def with_related(self, rows: Iterable[Dict[str, Any]], limit: int = 4,
                     relations: Optional[Dict[str, str]] = None) -> "FaultMemory":
        """This memory plus related lessons (graph rows from get_lessons_about), minus any it already has.
        relations: {graph node or entity: how it stands to the target}, shown next to each lesson about it."""
        from guardianhub.agents.lessons import entity_key
        own = {l.bullet_id for l in self.lessons}
        related = [l for l in (Lesson.from_bullet(r) for r in rows or []) if l and l.bullet_id not in own]
        rel = {entity_key(k) or k: v for k, v in (relations or {}).items() if v}
        return self.model_copy(update={"related": related[:limit],
                                       "relations": {l.entity: rel[l.entity] for l in related[:limit]
                                                     if l.entity in rel}})

    def investigation_mode(self, now: Optional[datetime.datetime] = None, reuse_hours: float = 6.0,
                           verify_hours: float = 72.0, min_confidence: float = 0.8, workload: Optional[str] = None,
                           namespace: Optional[str] = None,
                           session_id: Optional[str] = None) -> Tuple[str, Optional[Attempt]]:
        """
        ('reuse' | 'verify' | 'full', the attempt whose finding is reused or re-checked) for the next run, with no
        operator question. Only a FOUND cause the graph does not contradict, at >= min_confidence, counts; its age
        is the finding's own time. Reuse needs that run's evidence and a finding that was established (an
        'unverified' one, kept after a re-check that did not answer, is re-checked, not reused). With a
        `workload`, only findings about it count (a fault family spans workloads); a finding without a recorded
        workload counts only within the same mission (`session_id`).
        """
        now = now or datetime.datetime.now(datetime.timezone.utc)
        best: Optional[Tuple[datetime.datetime, Attempt]] = None
        for a in self.attempts:
            f = a.finding
            if not f or not f.found or f.confidence < min_confidence:
                continue
            if not _same_target(a, workload, namespace, session_id):
                continue
            when = _when(f.at or a.at)
            if when and (best is None or when > best[0]):
                best = (when, a)
        if best is None:
            return "full", None
        age_h = (now - best[0]).total_seconds() / 3600
        f = best[1].finding
        if reuse_hours > 0 and age_h <= reuse_hours and f.evidence and f.mode != "unverified":
            return "reuse", best[1]
        if verify_hours > 0 and age_h <= verify_hours:
            return "verify", best[1]
        return "full", None

    def select(self, attempts: int = 3, candidates: bool = True, lessons: int = 4) -> "FaultMemory":
        """What a run gets: the latest run that found a cause, then the most recent others (up to `attempts`);
        active lessons, then (if `candidates`) unconfirmed ones whose anchor no selected finding already covers."""
        ordered = sorted(self.attempts, key=lambda a: str(a.at or ""), reverse=True)
        found = next((a for a in ordered if a.finding and a.finding.found), None)
        picked = ([found] if found else []) + [a for a in ordered if a is not found]
        picked = sorted(picked[:attempts], key=lambda a: str(a.at or ""), reverse=True)
        covered = {a.finding.anchor for a in picked if a.finding and a.finding.anchor}
        chosen = [l for l in self.lessons if l.status == "active"]
        if candidates:
            chosen += [l for l in self.lessons if l.status == "candidate" and l.anchor not in covered]
        return self.model_copy(update={"attempts": picked, "lessons": chosen[:lessons],
                                       "related": self.related[:3],
                                       "total_attempts": self.total_attempts or len(self.attempts)})

    def commands_tried(self, limit: int = 8) -> List[Evidence]:
        seen, out = set(), []
        for a in self.attempts:
            for e in (a.finding.evidence if a.finding else []):
                key = " ".join(e.command.split())
                if key not in seen:
                    seen.add(key)
                    out.append(e)
        return out[:limit]

    def render(self, max_chars: int = 3500) -> str:
        """The selection as prompt text, most useful first, cut at whole sections to stay within max_chars.
        '' when there is nothing to say."""
        if self.empty:
            return ""
        total = self.total_attempts or len(self.attempts)
        head = (f"WHAT EARLIER RUNS OF THIS FAULT ESTABLISHED ({total} earlier run(s)"
                + (f"; the last {self.unresolved_streak} unresolved" if self.unresolved_streak else "") + ").\n"
                "Start from this instead of rediscovering it: check whether each point still holds, re-run a command "
                "only to see whether its result changed, and say in your answer what still holds and what no longer "
                "does.")
        sections: List[str] = []
        active = [l for l in self.lessons if l.status == "active"]
        if active:
            sections.append("Confirmed lessons (the same cause found by several runs):\n" + "\n".join(
                f"- {l.content}" + (f" [{l.anchor}]" if l.anchor else "")
                + (f" Tried: {l.tried}." if l.tried else "") + f" (seen {l.corroborations}x)" for l in active))
        for i, a in enumerate(self.attempts):
            f = a.finding
            title = (f"{'Latest run' if i == 0 else 'Earlier run'} {a.session_id} ({a.at or 'date unknown'}): "
                     f"mission {a.status}" + (f", verdict {a.verdict}" if a.verdict else ""))
            if not f:
                sections.append(title + (f". {_line(a.outcome, 200)}" if a.outcome else "") + ". No investigation result.")
                continue
            lines = [title, f"  Finding {f.status}, confidence {f.confidence:.1f}: {f.cause or 'no cause named'}"]
            if f.location != "unknown" or f.component:
                lines.append(f"  Where: {f.location}" + (f", {f.component}" if f.component else "")
                             + (f" [{f.anchor}]" if f.anchor else ""))
            if f.graph_verified is False:
                lines.append("  The dependency graph contradicted this blame: treat it as unlikely.")
            if f.explains_error is False:
                lines.append("  This cause does not explain the error the mission started from: do not build on it.")
            if f.next_step:
                lines.append(f"  Suggested next: {f.next_step}")
            sections.append("\n".join(lines))
        candidates = [l for l in self.lessons if l.status == "candidate"]
        if candidates:
            sections.append("Unconfirmed lessons (found once; verify before relying on them):\n" + "\n".join(
                f"- {l.content}" + (f" [{l.anchor}]" if l.anchor else "") for l in candidates))
        if self.related:
            sections.append("What other missions learned about the same components (other fault lines or agents; "
                            "check whether it applies here before relying on it):\n" + "\n".join(
                f"- {l.content}" + (f" [{l.entity or l.anchor}" + (f": {self.relations[l.entity]}"
                                                                    if l.entity in self.relations else "") + "]"
                                    if (l.entity or l.anchor) else "")
                + f" ({'confirmed' if l.status == 'active' else 'seen once'}"
                + (f", from {l.lineage_key}" if l.lineage_key else "") + ")" for l in self.related))
        tried = self.commands_tried()
        if tried:
            sections.append("Commands already run, with what they showed:\n" + "\n".join(
                f"- {e.command}" + (f"  ->  {e.observation}" if e.observation else "") for e in tried))
        out = head
        for s in sections:
            if len(out) + len(s) + 2 > max_chars:
                break
            out += "\n\n" + s
        return out if out != head else ""       # a heading with nothing under it tells a run nothing


def _usable_lineage(lineage_key: Optional[str]) -> bool:
    return bool(lineage_key) and not str(lineage_key).startswith("lin:unresolved:")


async def load_fault_memory(tenant_id: Optional[str], lineage_key: Optional[str], *, fingerprint: Optional[str] = None,
                            template_id: Optional[str] = None, exclude_session: Optional[str] = None,
                            limit: int = 10, lessons: Optional[Iterable[Dict[str, Any]]] = None,
                            ledger: Any = None) -> FaultMemory:
    """Earlier runs of the fault line from the mission ledger (newest first, without `exclude_session`), each with
    its investigation and verdict, plus `lessons` (graph rows). Best effort: what cannot be read is left out.

    A run's own mission counts too: when `exclude_session` is a re-run (-R<n>), run 1's lineage is read as well, and
    run 1 itself. R2 of B577786C (2 Dec) was filed under a lineage of its own and started with 0 earlier runs,
    though R1 had diagnosed the same fault on the same workload hours before."""
    memory = FaultMemory(lineage_key=lineage_key, fingerprint=fingerprint, template_id=template_id,
                         lessons=[l for l in (Lesson.from_bullet(r) for r in lessons or []) if l])
    if not tenant_id:
        return memory
    # What an administrator told this run to leave out (ignored_memories.py): asked here, before `ledger` is made,
    # because runs are read from the ledger and not through a memory manager
    from guardianhub.agents import ignored_memories as im
    try:
        ignored = await im.ignored_by(tenant_id, exclude_session) if ledger is None else im.NOTHING
    except im.ChoiceUnknown as e:
        logger.warning(f"⚠️ [FAULT_MEMORY] nothing used, what to ignore could not be read ({e})")
        return FaultMemory(lineage_key=lineage_key, fingerprint=fingerprint, template_id=template_id)
    if ledger is None:
        from guardianhub.agents.mission_ledger import MissionLedgerClient
        ledger = MissionLedgerClient(tenant_id)
    import re
    mission_key = re.sub(r"-R\d+$", "", str(exclude_session or ""))
    base = None
    if mission_key and mission_key != exclude_session:
        try:
            base = await ledger.get_mission(mission_key)
        except Exception as e:
            logger.debug(f"[FAULT_MEMORY] {mission_key}: run 1 not read ({e})")
    lineages = [l for l in dict.fromkeys([lineage_key, (base or {}).get("lineage_key")]) if _usable_lineage(l)]
    found: Dict[str, Dict[str, Any]] = {}
    if base and base.get("session_id"):
        found[base["session_id"]] = base
    for lin in lineages:
        try:
            for m in await ledger.list_missions(lineage_key=lin, limit=limit + 1) or []:
                if m.get("session_id"):
                    found.setdefault(m["session_id"], m)
        except Exception as e:
            logger.warning(f"⚠️ [FAULT_MEMORY] {lin}: missions not read ({e})")
    if not found:
        return memory
    missions = sorted((m for sid, m in found.items() if sid != exclude_session and sid not in ignored),
                      key=lambda m: str(m.get("created_at") or ""), reverse=True)[:limit]

    async def step(session_id: str, step_id: str) -> Any:
        try:
            return await ledger.get_step_data(session_id, step_id)
        except Exception:
            return None

    async def attempt(m: Dict[str, Any]) -> Attempt:
        sid = m["session_id"]
        diagnosis, verdict = await asyncio.gather(step(sid, "diagnosis"), step(sid, "mission_verdict"))
        at = m.get("finished_at") or m.get("created_at")
        return Attempt(session_id=sid, at=str(at) if at else None, status=str(m.get("status") or "UNKNOWN"),
                       verdict=(verdict or {}).get("verdict") if isinstance(verdict, dict) else None,
                       outcome=_line(m.get("error"), 300), finding=Finding.from_investigation(diagnosis, sid, at))

    memory.attempts = sorted(await asyncio.gather(*(attempt(m) for m in missions)),
                             key=lambda a: str(a.at or ""), reverse=True)
    memory.total_attempts = len(memory.attempts)
    return memory
