"""
Sentinel specs: the format, its loader, validation, templating and plan building (pure: dicts in, dicts out).

A sentinel is one signal source for one domain (a mailbox, Loki errors, Prometheus metrics, a corpus to refresh). Its
JSON spec says everything needed to run it:

    adapter      how to fetch: the harvest steps, parameterised by {{adapter.*}}
    pipelines    inference and training. Both have the SAME shape: adapter steps (with that pipeline's adapter
                 parameters) + stages + mission metadata + schedule. They differ only in parameters and stages.
    owner        the agent that runs it (its `owner_agent`, the mission's agent_name); optional, the caller's default
    tier         system | product | operator (docs/plans/completed/agent-tiers-and-sentinels.md); optional, informational

Specs live in an owner's folder (platform defaults, reviewed in git). A tenant adds or overrides sentinels in
<folder>/<tenant>/*.json: the same sentinel_id replaces the default; {"sentinel_id": "...", "enabled": false} alone
switches a platform sentinel off (its schedules are removed); {"sentinel_id": "...", "paused": true} keeps its
schedules but paused, so a round can still be started by hand (`temporal schedule trigger`); "sentinel_id": "*"
pauses every platform sentinel for that tenant.

Templating: "{{tenant}}", "{{session_id}}", "{{rand8}}", "{{vars.X}}", "{{adapter.X}}", "{{privacy}}",
"{{env.NAME|default}}", "{{input.X}}" (what a webhook-triggered pipeline was handed).
A value that is exactly one placeholder keeps the placeholder's type (ints stay ints); a placeholder that resolves to
null removes that key (e.g. no window: the activity's own default).

Declared DNA: a pipeline's optional "dna" block says what kind of mission its signals are (plan, expected context,
result view, gates). It is validated here, rendered with the run's context into the mission's
metadata.declared_dna and "{{dna}}" (for the steps that hand it on, e.g. to Dhruv), and rendered per record by
guardianhub.sentinels.dna.for_record. "{{record.X}}" is left for that second stage.

Triggers: a pipeline runs on its schedule ("schedule": {"every_min"|"cron"}), or, with "trigger": "webhook", only
when something pushes to it (build_pipeline(..., inputs={...}) and start the workflow). Webhook pipelines need no
schedule and are not registered with Temporal.

Where signals go: a pipeline's "deliver_to" is "dhruv" (default: the stage that runs Dhruv as a child resolves them and
starts their missions) or "sutram" (that stage becomes send_signals: guardianhub.sentinels.signals).

Running them: guardianhub.sentinels.scheduler.SentinelScheduler (Temporal schedules, reconciled).
"""
import copy
import json
import logging
import os
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from guardianhub.sentinels.dna import validate_dna

logger = logging.getLogger(__name__)

SPEC_VERSION = 1
PIPELINES = ("inference", "training")
TIERS = ("system", "product", "operator")
DELIVER_TO = ("dhruv", "sutram")
IGNITION = "initiate_sutram_mission"        # the step of a child plan that says it is the hand-over to Dhruv
_TOKEN = re.compile(r"\{\{\s*([^}]+?)\s*\}\}")
_DROP = object()


class SpecError(ValueError):
    pass


# ── loading ──────────────────────────────────────────────────────────────────────────────────────────
def load_specs(tenant_id: str, spec_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Platform specs, then the tenant's own (same sentinel_id overrides). Invalid specs are skipped, loudly."""
    specs: Dict[str, Dict[str, Any]] = {}
    for folder in (spec_dir, spec_dir / tenant_id):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.json")):
            try:
                spec = json.loads(path.read_text(encoding="utf-8"))
                sid = spec.get("sentinel_id")
                if folder != spec_dir and spec.get("enabled") is False and "pipelines" not in spec and sid in specs:
                    # {"sentinel_id": "...", "enabled": false}: the platform sentinel, switched off for this tenant
                    specs[sid] = {**copy.deepcopy(specs[sid]), "enabled": False}
                    logger.info(f"⏸️ [SENTINEL_SPEC] {path.name} switches '{sid}' off for {tenant_id}")
                    continue
                if folder != spec_dir and isinstance(spec.get("paused"), bool) and "pipelines" not in spec and (
                        sid in specs or sid == "*"):
                    # {"sentinel_id": "...", "paused": true}: scheduled, but paused (a round only when triggered)
                    for target in (list(specs) if sid == "*" else [sid]):
                        specs[target] = {**copy.deepcopy(specs[target]), "paused": spec["paused"]}
                    logger.info(f"⏯️ [SENTINEL_SPEC] {path.name} sets paused={spec['paused']} on "
                                f"{'every platform sentinel' if sid == '*' else repr(sid)} for {tenant_id}")
                    continue
                errors = validate(spec)
                if errors:
                    logger.error(f"❌ [SENTINEL_SPEC] {path.name} rejected: {'; '.join(errors)}")
                    continue
                if spec["sentinel_id"] in specs:
                    logger.info(f"🔁 [SENTINEL_SPEC] {path.name} overrides '{spec['sentinel_id']}' for {tenant_id}")
                specs[spec["sentinel_id"]] = spec
            except Exception as e:
                logger.error(f"❌ [SENTINEL_SPEC] {path.name} unreadable: {e}")
    return specs


# ── validation ───────────────────────────────────────────────────────────────────────────────────────
def validate(spec: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if spec.get("spec_version") != SPEC_VERSION:
        errors.append(f"spec_version must be {SPEC_VERSION}")
    for key in ("sentinel_id", "domain", "kind", "adapter", "pipelines"):
        if not spec.get(key):
            errors.append(f"missing '{key}'")
    if spec.get("tier") is not None and spec.get("tier") not in TIERS:
        errors.append(f"tier must be one of {', '.join(TIERS)}")
    if spec.get("owner_agent") is not None and not isinstance(spec.get("owner_agent"), str):
        errors.append("owner_agent must be an agent name")
    adapter = spec.get("adapter") or {}
    if not adapter.get("steps"):
        errors.append("adapter.steps is empty")
    out = (adapter.get("expects") or {}).get("output_anchor")
    adapter_ids = [s.get("step_id") for s in adapter.get("steps") or []]
    if out and out not in adapter_ids:
        errors.append(f"adapter.expects.output_anchor '{out}' is not an adapter step")
    pipelines = spec.get("pipelines") or {}
    if not any(pipelines.get(p) for p in PIPELINES):
        errors.append("no pipeline defined (inference or training)")
    for name in PIPELINES:
        p = pipelines.get(name)
        if not p:
            continue
        where = f"pipelines.{name}"
        webhook = p.get("trigger") == "webhook"
        if p.get("trigger") not in (None, "schedule", "webhook"):
            errors.append(f"{where}.trigger must be 'schedule' or 'webhook'")
        for key in ("workflow_id", "mission", "adapter") + (() if webhook else ("schedule", "schedule_id")):
            if key not in p:
                errors.append(f"{where}: missing '{key}'")
        sched = p.get("schedule") or {}
        if not webhook and not (sched.get("every_min") or sched.get("cron")):
            errors.append(f"{where}.schedule needs every_min or cron")
        if "template_id" not in (p.get("mission") or {}):
            errors.append(f"{where}.mission needs template_id")
        errors += _check_steps(adapter.get("steps", []) + (p.get("stages") or []), where)
        if p.get("deliver_to") is not None and "{{" not in str(p["deliver_to"]) and p["deliver_to"] not in DELIVER_TO:
            errors.append(f"{where}.deliver_to must be one of {', '.join(DELIVER_TO)}")
        elif p.get("deliver_to") not in (None, "dhruv") and not any(_hands_over(st) for st in p.get("stages") or []):
            errors.append(f"{where}.deliver_to: no stage hands over to Dhruv")
        if "dna" in p:
            errors += validate_dna(p["dna"], f"{where}.dna")
    return errors


def _hands_over(st: Dict[str, Any]) -> bool:
    """A stage that has Dhruv resolve the signals and start their missions."""
    return any(c.get("action_name") == IGNITION for c in (st.get("child") or {}).get("steps") or [])


def _to_sutram(st: Dict[str, Any], owner: str) -> Dict[str, Any]:
    """The stage that handed over to Dhruv as one that sends the same records to Sutram."""
    steps = st["child"]["steps"]
    first = steps[0].get("action_input") or {}
    last = next(c for c in steps if c.get("action_name") == IGNITION).get("action_input") or {}
    dna = next((c["action_input"]["declared_dna"] for c in steps if (c.get("action_input") or {}).get("declared_dna")), None)
    return {"step_id": "send_signals", "step_name": "Send the signals to Sutram", "action_name": "send_signals",
            "agent_name": owner, "dependencies": st.get("dependencies") or [],
            "action_input": {"source_anchor": first.get("source_anchor"), "target_agent": owner, "timeout_seconds": 300,
                             "retry_attempts": 10, **({"source_user": last["source_user"]} if last.get("source_user") else {}),
                             **({"declared_dna": dna} if dna else {})}}


def _check_steps(steps: List[Dict[str, Any]], where: str) -> List[str]:
    errors, seen = [], set()
    for st in steps:
        sid = st.get("step_id")
        if not sid or not st.get("action_name") or not st.get("agent_name"):
            errors.append(f"{where}: step {sid or '?'} needs step_id, action_name, agent_name")
            continue
        if sid in seen:
            errors.append(f"{where}: duplicate step_id '{sid}'")
        for dep in st.get("dependencies") or []:
            if dep not in seen:
                errors.append(f"{where}: '{sid}' depends on '{dep}', which is not an earlier step")
        seen.add(sid)
        child = st.get("child")
        if child:
            if not child.get("workflow") or not child.get("steps"):
                errors.append(f"{where}: child of '{sid}' needs workflow and steps")
            else:
                errors += _check_steps(child["steps"], f"{where}/{sid}")
    return errors


# ── templating ───────────────────────────────────────────────────────────────────────────────────────
def _lookup(expr: str, ctx: Dict[str, Any]) -> Any:
    if expr.startswith("env."):
        name, _, default = expr[4:].partition("|")
        value = os.getenv(name.strip())
        return value if value not in (None, "") else (default if _ else None)
    head, _, rest = expr.partition(".")
    value = ctx.get(head)
    for part in rest.split(".") if rest else []:
        value = value.get(part) if isinstance(value, dict) else None
    return value


def _deferred(expr: str, ctx: Dict[str, Any]) -> bool:
    """{{record.X}} belongs to one record (guardianhub.sentinels.dna.for_record), not to the run: kept as written."""
    return expr.strip().startswith("record.") and "record" not in ctx


def render(value: Any, ctx: Dict[str, Any]) -> Any:
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            r = render(v, ctx)
            if r is not _DROP:
                out[k] = r
        return out
    if isinstance(value, list):
        return [r for r in (render(v, ctx) for v in value) if r is not _DROP]
    if not isinstance(value, str) or "{{" not in value:
        return value
    whole = _TOKEN.fullmatch(value.strip())
    if whole and _deferred(whole.group(1), ctx):
        return value
    if whole:
        resolved = _lookup(whole.group(1), ctx)
        resolved = render(resolved, ctx) if isinstance(resolved, str) and "{{" in resolved else resolved
        if resolved is None:
            return _DROP
        return _coerce(resolved)
    return _TOKEN.sub(lambda m: m.group(0) if _deferred(m.group(1), ctx) else "" if _lookup(m.group(1), ctx) is None else str(render(_lookup(m.group(1), ctx), ctx)), value)


def _coerce(v: Any) -> Any:
    if isinstance(v, str) and re.fullmatch(r"-?\d+", v.strip()):
        return int(v)
    return v


# ── plan building (pure: dicts in, dicts out) ────────────────────────────────────────────────────────
def build_pipeline(spec: Dict[str, Any], pipeline: str, tenant_id: str,
                   session_id: Optional[str] = None, rand8: Optional[str] = None,
                   inputs: Optional[Dict[str, Any]] = None, owner: Optional[str] = None) -> Dict[str, Any]:
    """Everything a schedule needs, as plain data: {schedule_id, workflow_id, schedule, policy, mission}.
    `inputs` is what a webhook handed the pipeline, available to the spec as {{input.X}}. `owner` is the agent
    that runs it when the spec names none (its owner_agent)."""
    p = (spec.get("pipelines") or {}).get(pipeline)
    if not p:
        raise SpecError(f"{spec.get('sentinel_id')}: no '{pipeline}' pipeline")
    session_id = session_id or f"{p.get('session_prefix', 'SENTINEL')}_{uuid.uuid4().hex[:12]}"
    ctx: Dict[str, Any] = {"tenant": tenant_id, "session_id": session_id, "rand8": rand8 or uuid.uuid4().hex[:8],
                           "input": inputs or {}}
    ctx["vars"] = render(spec.get("vars") or {}, ctx)
    ctx["adapter"] = render(p.get("adapter") or {}, ctx)
    # "{{privacy}}": the sentinel's privacy block (guardianhub.privacy), passed whole to the steps that store text
    ctx["privacy"] = render(spec.get("privacy") or {}, ctx)
    # "{{dna}}": the pipeline's declared DNA with the run's values ({{record.X}} still to fill, per record)
    if p.get("dna"):
        ctx["dna"] = render(copy.deepcopy(p["dna"]), ctx)

    owner_name = spec.get("owner_agent") or owner or "akshi-agent-service"
    stages = copy.deepcopy(p.get("stages") or [])
    deliver_to = render(p.get("deliver_to"), ctx) if p.get("deliver_to") else "dhruv"
    if deliver_to not in DELIVER_TO:
        raise SpecError(f"{spec['sentinel_id']}: deliver_to must be one of {', '.join(DELIVER_TO)}, not {deliver_to!r}")
    if deliver_to == "sutram":
        stages = [_to_sutram(st, owner_name) if _hands_over(st) else st for st in stages]
    steps = [_step(s, ctx, session_id) for s in copy.deepcopy(spec["adapter"]["steps"]) + stages]
    mission = render(copy.deepcopy(p["mission"]), ctx)
    reflection = mission.pop("reflection", f"Sentinel {spec['sentinel_id']} {pipeline} pipeline.")
    mission["metadata"] = {**(mission.get("metadata") or {}), "tenant_id": tenant_id,
                           "sentinel_id": spec["sentinel_id"], "sentinel_domain": spec["domain"],
                           "sentinel_pipeline": pipeline,
                           **({"declared_dna": ctx["dna"]} if ctx.get("dna") else {})}
    mission.update({"agent_name": owner_name,
                    "macro_plan": {"steps": steps, "reflection": reflection, "confidence_score": 1.0}})
    mission.setdefault("session_id", "")
    return {
        "sentinel_id": spec["sentinel_id"],
        "pipeline": pipeline,
        "trigger": p.get("trigger") or "schedule",
        "schedule_id": render(p.get("schedule_id"), ctx),
        "workflow_id": render(p["workflow_id"], ctx),
        "schedule": render(p.get("schedule") or {}, ctx),
        "policy": render(p.get("policy") or {}, ctx),
        "mission": mission,
        "dna": ctx.get("dna"),
    }


def _step(st: Dict[str, Any], ctx: Dict[str, Any], session_id: str) -> Dict[str, Any]:
    child = st.pop("child", None)
    step = render(st, ctx)
    step.setdefault("dependencies", [])
    step.setdefault("action_input", {})
    if child:
        child = render(child, ctx)
        step.update({
            "intervention_workflow_name": child["workflow"],
            "status": "pending", "session_id": session_id, "is_dry_run": False,
        })
        step["action_input"] = {**step["action_input"], "task_queue": child.get("task_queue"),
                                "macro_plan": {"steps": [render(s, ctx) for s in child["steps"]],
                                               "reflection": child.get("reflection", "")}}
    return step


# ── models ─────────────────────────────────────────────────────────────────────────
def to_mission_request(mission: Dict[str, Any]):
    """Plain mission dict → guardianhub MissionRequest (child plans become the JSON the workflows expect)."""
    from guardianhub.models.template.agent_plan import SovereignStep, MacroPlan, MissionRequest, DNAExpectationContract

    def plan(d: Dict[str, Any]) -> MacroPlan:
        steps = []
        for s in d["steps"]:
            s = dict(s)
            ai = dict(s.get("action_input") or {})
            if isinstance(ai.get("macro_plan"), dict):
                ai["macro_plan"] = plan(ai["macro_plan"]).model_dump_json()
            s["action_input"] = ai
            steps.append(SovereignStep(**s))
        return MacroPlan(steps=steps, reflection=d.get("reflection", ""),
                         **({"confidence_score": d["confidence_score"]} if "confidence_score" in d else {}))

    m = dict(mission)
    m["macro_plan"] = plan(m["macro_plan"])
    if m.get("dna_expectation_contract"):
        m["dna_expectation_contract"] = DNAExpectationContract(**m["dna_expectation_contract"])
    return MissionRequest(**m)
