"""
Lessons: what a run found about a problem, kept as a ContextBullet (type DIAGNOSIS) on the mission's MissionBlueprint
and fed back into later runs of the same problem. Domain-free: it reads only the normalized step outcomes of
guardianhub.agents.outcome (an agent maps its own statuses onto them), so aiops faults and mail triage alike learn.

    derive_lessons(template_id, step_reports, ...) -> {"lesson": bullet | None, "outcome": outcome | None}   (pure)

Like constraints (guardianhub.agents.learning), a lesson comes from a verdict, never from a model's opinion alone:

  lesson    a step's outcome is a `finding` with found=True and a cause, unless the entity graph contradicts it
            (verified=False). Stored as a CANDIDATE. The same finding again, from another run, bumps its
            corroborations; at CORROBORATIONS_TO_ACTIVATE it turns ACTIVE.
            "The same" is decided by the entity graph when the finding carries an `anchor` (what it is about,
            resolved onto the graph: 'openclaw/openclaw-gateway', 'yantram-agents/aiops-service#OPENCLAW_GATEWAY_URL',
            a mailbox rule): lineage + location + anchor, however the run saw or worded it. Without an anchor it
            is template + incident fingerprint + location, and only without a fingerprint the component text too.
  outcome   a run applied a `change` and its `check`s ran afterwards: none found the problem -> the lesson WORKED
            (helpful, ACTIVE); one still found it -> it did not (harmful; REFUTED once harmful outweighs helpful).

Only ACTIVE lessons are read back (load_mission_lessons), so an unconfirmed finding never steers a plan.
A person can set status=rejected on a bullet; nothing here changes a rejected or refuted lesson's status back.
"""
import hashlib
import re
from typing import Any, Dict, Iterable, List, Optional

from guardianhub.agents.outcome import CHANGE, FINDING, checks_state, outcome_of

ACTIVE, CANDIDATE, REFUTED = "active", "candidate", "refuted"
LESSON_TYPE = "DIAGNOSIS"
READ_TYPES = ["DIAGNOSIS", "STRATEGY", "PITFALL", "MISSING_CAPABILITY"]
CORROBORATIONS_TO_ACTIVATE = 2


_NOT_A_WORKLOAD = {"namespace", "unknown", "none", "n/a", "null", "pod", "service", "workload"}
_POD_SUFFIX = re.compile(r"-[a-z0-9]{8,10}-[a-z0-9]{5}$")


def entity_key(anchor: Any) -> Optional[str]:
    """The entity a lesson is about, as 'namespace/workload', so lessons from any mission line or agent about the
    same thing meet: anchors name it as a Service ('yantram-core/tool-registry-service'), a workload
    ('yantram-core/tool-registry'), a pod or a setting ('.../aiops-service#OPENCLAW_GATEWAY_URL'). None when it
    names no workload (a mailbox rule, or a guessed target such as 'yantram-core/namespace')."""
    a = str(anchor or "").strip().lower().split("#", 1)[0].strip("/ ")
    if "/" not in a:
        return None
    ns, name = a.split("/", 1)
    # graph nodes name a kind for some workloads ('yantram-obs/deployment:langfuse-worker')
    name = _POD_SUFFIX.sub("", name.split("/", 1)[0].split(":", 1)[-1])
    name = re.sub(r"-(service|svc)$", "", name)
    if not ns or not name or name in _NOT_A_WORKLOAD or name == ns:
        return None
    return f"{ns}/{name}"


def entity_candidates(key: Optional[str]) -> Dict[str, Any]:
    """How an entity key ('namespace/workload') can be named in the dependency graph, to link a lesson to its Entity
    node (ContextBullet -[:ABOUT]-> Entity); guardianhub.graph.links.entity_params with the 'entity' prefix."""
    from guardianhub.graph.links import entity_params
    return entity_params(key, "entity")


def _about_cypher() -> str:
    from guardianhub.graph.links import link_entity_cypher
    return link_entity_cypher("b", "ABOUT", "entity", carry=False)


# The Cypher that links a lesson `b` to the Entity nodes its entity names (parameters from entity_candidates); used
# when a lesson is written and by the backfill (neo4j-db migrations/002)
ABOUT_ENTITY_CYPHER = _about_cypher()


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _one_line(text: Any, limit: int = 600) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def lineage_of(template_id: Optional[str], lineage_key: Optional[str] = None) -> Optional[str]:
    """'dna:fam:prompt_not_found:1' -> 'lin:fam:prompt_not_found' when no lineage key was given."""
    if lineage_key:
        return lineage_key
    m = re.match(r"^dna:(fam:[^:]+)", str(template_id or ""))
    return f"lin:{m.group(1)}" if m else None


def lesson_id(template_id: str, fingerprint: Optional[str], location: str, component: str,
              anchor: Optional[str] = None, lineage: Optional[str] = None) -> str:
    """Stable id: the same fault, located in the same place, is one lesson however the model words it."""
    if anchor:
        # The anchor already says where. The location label is the model's and drifts between runs of one fault
        # (5C91B125, 27 Nov: the same Langfuse base64 error filed as dependency, then code, then code), so it is
        # left out: one anchored cause is one lesson however a run labels it.
        key = f"anchor|{lineage or template_id}|{anchor.strip().lower()}"
    elif fingerprint:
        # The incident's signature already says which fault this is; the component is the model's wording of
        # where (059E9A7D: "data-principal-service (create_dpdp_consents_with_notice activity), dependency: ..." vs
        # "data-principal-service (CREATE_DPDP_CONSENT_WITH_NOTICE REST activity, ...)" made two lessons of one)
        key = f"sig|{template_id}|{fingerprint}|{location.lower()}"
    else:
        key = f"{template_id}|{fingerprint or ''}|{location.lower()}|{' '.join(component.lower().split())[:120]}"
    return "LES-" + hashlib.sha1(key.encode()).hexdigest()[:12]


def derive_lessons(template_id: str, step_reports: Iterable[Any], session_id: Optional[str] = None,
                   lineage_key: Optional[str] = None, fingerprint: Optional[str] = None) -> Dict[str, Any]:
    reports = list(step_reports or [])
    outcomes = [(r, outcome_of(r)) for r in reports]
    lineage = lineage_of(template_id, lineage_key)
    lesson = None
    # verified=False: the entity graph contradicts the finding (a dependency on no recorded path, a setting that
    # does resolve). Kept on the step as the agent's answer, never stored as a lesson.
    found = next((o for _, o in outcomes if o and o.get("role") == FINDING and o.get("found") and o.get("cause")
                  and o.get("verified") is not False), None)
    if found and template_id:
        location = str(found.get("location") or "unknown").lower()
        component = _one_line(found.get("component") or "", 120)
        nxt = _one_line(found.get("next_step"), 400)
        content = (f"Cause: {_one_line(found['cause'])} (in {location}"
                   f"{', ' + component if component else ''})." + (f" Next step: {nxt}" if nxt else ""))
        anchor = _one_line(found.get("anchor"), 200) or None
        if anchor and "/" in anchor and entity_key(anchor) is None:
            anchor = None        # a guessed target ('yantram-core/namespace') is not what the cause is about
        lesson = {
            "bullet_id": lesson_id(template_id, fingerprint, location, component, anchor, lineage),
            "anchor": anchor,
            "entity": entity_key(anchor),      # what it is about, for recall across mission lines and agents
            "template_id": template_id, "lineage_key": lineage, "fingerprint": fingerprint,
            "type": LESSON_TYPE, "content": content, "fault_location": location, "component": component,
            "cause": _one_line(found["cause"]), "next_step": nxt or None,
            "source": "investigation", "source_trace": session_id,
        }

    outcome = None
    applied = next(((r, o) for r, o in outcomes if o and o.get("role") == CHANGE and o.get("applied")), None)
    if applied is not None:
        state = checks_state(o for r, o in outcomes if r is not applied[0])
        worked = {"absent": True, "present": False}.get(state or "")
        if worked is not None:
            action = str(applied[1].get("action") or _get(applied[0], "tool_name") or _get(applied[0], "step_id")
                         or "change")
            outcome = {"template_id": template_id, "lineage_key": lineage, "fingerprint": fingerprint,
                       "action": re.sub(r"^step_\d+_(phase_\d+_)?", "", action), "worked": worked,
                       "session_id": session_id}
    return {"lesson": lesson, "outcome": outcome}


def render_lessons(lessons: Iterable[Dict[str, Any]], limit: int = 3) -> str:
    """Active lessons as plan / task text ('' when there are none)."""
    rows = [f"- {_one_line(l.get('content'), 500)} (confirmed {int(l.get('helpful') or 0)}x"
            f"{', ' + str(l['tried']) if l.get('tried') else ''})" for l in list(lessons or [])[:limit]]
    return ("Verified lessons from earlier runs of this fault (check they still hold):\n" + "\n".join(rows)) if rows else ""


def find_key(obj: Any, key: str, depth: int = 6) -> Optional[Any]:
    """First value of `key` in a nested dict/list (mission metadata carries the incident's fingerprint deep down)."""
    if depth < 0:
        return None
    if isinstance(obj, dict):
        if obj.get(key):
            return obj[key]
        for v in obj.values():
            hit = find_key(v, key, depth - 1)
            if hit:
                return hit
    elif isinstance(obj, list):
        for v in obj[:50]:
            hit = find_key(v, key, depth - 1)
            if hit:
                return hit
    return None
