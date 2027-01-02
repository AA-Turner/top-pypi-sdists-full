"""
What a mission may do: the abilities its organization, purpose, lineage and DNA leave it. Plan (guardianhub):
docs/plans/active/purpose-policy-and-tool-enforcement-2026-12-26.md.

    level   {"level": "organization" | "purpose" | "lineage" | "dna", "key": ..., "mode": ..., "abilities": {...}}
    merge(levels) -> {"mode", "abilities": {ability: allow | ask | never}, "set_by": {ability: level}} or None

Each level only tightens the ones above it. An ability no level names is not allowed (`never`); no level at all means
nobody has set rules, and nothing is checked. Rules are kept in `ability_rules` (guardianhub.db.models.AbilityRule);
tool-registry merges them and sends the result with the mission, as it does the purpose's masking.

A policy may also hold `tools`, {"<agent>/<tool>": ask | never}: one tool of one agent an administrator tightened, on top of
what its abilities get. The tool has the name the agent gives it, without its MCP server's.

Two places carry the decision out, neither of them the model: `check_step` here, for a step the agent runs itself, and
the yantram-tool-policy plugin in OpenClaw, which gets the mission's policy before a session starts (`bind`).
"""
from __future__ import annotations

import asyncio
import json
from typing import Any, Awaitable, Callable, Dict, Iterable, List, Optional

from guardianhub import get_logger
from guardianhub.models.governance import AbilitiesPolicy

logger = get_logger(__name__)

ABILITIES = tuple(f for f in AbilitiesPolicy.model_fields if f != "mode")
VALUES = ("allow", "ask", "never")              # each stricter than the one before
MODES = ("shadow", "enforce")
BIND = "yantram.policy.bind"                    # the plugin's gateway method
BIND_TRIES, BIND_WAIT_S = 4, 3.0
NOT_ALLOWED = "NOT_ALLOWED"
READING = frozenset({"read_client_data", "read_systems", "search_library"})     # changes nothing, sends nothing out
_DECLARED: Dict[str, List[str]] = {"send_signals": []}      # steps that are plain activities, without @ashtadhyayi_tool
_LATE: set = set()                              # steps that ask with before_change, once they know there is something to do
_SANDBOXED: set = set()                         # steps whose commands run in the OpenClaw sandbox and nowhere else
_JUDGED: set = {"send_signals"}                 # steps that need no ability, or only ones that read, and still do something
# The steps that carry out the platform's locked gates: is this person registered, and what they answered themselves. No
# rule switches a locked gate off, so none decides over these. Named here, not by the agent: no agent exempts itself. A
# model that calls the same tool through OpenClaw is still held to the mission's rules.
LOCKED_GATE_STEPS = {"data-principal-service": frozenset({"check_data_principal_exists", "create_data_principal_with_consents",
                                                          "create_dpdp_consents_with_notice"})}


class PolicyNotApplied(RuntimeError):
    """A mission whose rules must be enforced was not sent to OpenClaw: its plugin did not take them."""


def check_names(abilities: Iterable[str]) -> List[str]:
    unknown = [a for a in abilities if a not in ABILITIES]
    if unknown:
        raise ValueError(f"not an ability: {', '.join(map(str, unknown))}. There are: {', '.join(ABILITIES)}")
    return list(abilities)


def declare(steps: Dict[str, Iterable[str]], late: Iterable[str] = (), sandboxed: Iterable[str] = (),
            judged: Iterable[str] = ()) -> None:
    """What an agent's own steps need, for steps that have no @ashtadhyayi_tool: {activity name: abilities}.

    late        steps that call `before_change` themselves, right before they change something. A step that finds nothing
                to change then asks nobody. What is `never` allowed is still refused before the step starts.
    sandboxed   steps whose commands run only in the OpenClaw sandbox. `ask` for run_commands is about commands on our
                systems, so it does not hold these; `never` does. The plugin in OpenClaw goes by the same rule.
    judged      steps that need no ability (or only ones that read) and still do something of our own: start a mission, keep
                a draft. The risk check of a plan (plan_risk.reads_only) never takes one of these for a step that only reads."""
    unknown = [name for name in (*late, *sandboxed, *judged) if name not in steps]
    if unknown:
        raise ValueError(f"not among the declared steps: {', '.join(unknown)}")
    _DECLARED.update({name: check_names(needs) for name, needs in steps.items()})
    _LATE.update(late)
    _SANDBOXED.update(sandboxed)
    _JUDGED.update(judged)


def needs_of(tool: str, meta: Optional[Dict[str, Any]] = None) -> Optional[List[str]]:
    """The abilities a step's tool declares; None when it declares nothing. `meta`: its annotation, else looked up."""
    if meta is None:
        from guardianhub.agents.step_events import TOOL_META
        meta = TOOL_META.get(tool) or {}
    found = meta.get("abilities")
    return found if found is not None else _DECLARED.get(tool)


def only_reads(tool: str) -> bool:
    """Whether a step says that it only reads. One that says nothing does not."""
    needs = needs_of(tool)
    return needs is not None and set(needs) <= READING and tool not in _JUDGED


def merge(levels: Iterable[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The levels, the highest first, as one policy. Raises on a rule that cannot be read: it must not pass as allowed."""
    mode, abilities, set_by, any_level = "shadow", {}, {}, False
    for level in levels:
        rules = AbilitiesPolicy.model_validate({**(level.get("abilities") or {}), "mode": level.get("mode")}
                                               ).model_dump(exclude_none=True)
        if rules.pop("mode", None) == "enforce":
            mode, any_level = "enforce", True
        for name, value in rules.items():
            any_level = True
            if name not in abilities or VALUES.index(value) > VALUES.index(abilities[name]):
                abilities[name], set_by[name] = value, level["level"]
    if not any_level:
        return None
    for name in ABILITIES:
        if name not in abilities:
            abilities[name], set_by[name] = "never", "not set"
    return {"mode": mode, "abilities": abilities, "set_by": set_by}


def tools_of(policy: Dict[str, Any], agent: str) -> Dict[str, str]:
    """{tool: ask | never} an administrator set for this agent's tools. A word nobody knows counts as never."""
    return {key.partition("/")[2]: value if value in ("ask", "never") else "never"
            for key, value in (policy.get("tools") or {}).items() if key.partition("/")[0] == agent}


def _agent() -> str:
    from guardianhub.config.settings import settings
    return settings.service.name


def _value(policy: Dict[str, Any], ability: str, sandboxed: bool = False) -> str:
    value = policy["abilities"].get(ability, "never")
    return "allow" if sandboxed and ability == "run_commands" and value == "ask" else value


def decide(policy: Dict[str, Any], needs: Optional[Iterable[str]], own: Optional[str] = None,
           sandboxed: bool = False) -> Dict[str, Any]:
    """{decision: allow | ask | never | undeclared, ability, level} for a tool that needs these abilities. `needs` None:
    the tool does not say what it needs; []: it needs none. `own`: what an administrator set for this very tool.
    `sandboxed`: its commands run in the sandbox (see `declare`)."""
    if own == "never":
        return {"decision": "never", "ability": None, "level": "tool"}
    if needs is None:
        return {"decision": "undeclared", "ability": None, "level": None}
    out = {"decision": "allow", "ability": None, "level": None}
    for name in needs:
        value = _value(policy, name, sandboxed)
        if VALUES.index(value) > VALUES.index(out["decision"]):
            out = {"decision": value, "ability": name, "level": policy["set_by"].get(name, "not set")}
    return {"decision": "ask", "ability": None, "level": "tool"} if own == "ask" and out["decision"] == "allow" else out


async def of_mission(without_rules: bool = False) -> Optional[Dict[str, Any]]:
    """{mission, policy} of the mission the running code works for; None without one, or when nobody set rules
    (`without_rules`: then too, with an empty policy).
    Raises when the mission can't be read."""
    from guardianhub.agents import mission_ledger, mission_stop
    from guardianhub.privacy import working_for
    where = working_for()
    if not where or not mission_ledger.ledger_enabled():
        return None
    for session in where[1]:
        mission = await mission_stop.read_mission(where[0], session)
        if mission:
            sent = mission.get("abilities") or None
            return ({"mission": session, "tenant": where[0], "purpose": (sent or {}).get("purpose_code"), "policy": sent or {}}
                    if sent or without_rules else None)
    return None


async def _kept(found: Dict[str, Any], **fields: Any) -> None:
    """_record, and on the mission itself, where Studio and the chat read it."""
    from guardianhub.agents import policy_records
    _record(mission=found["mission"], **fields)
    await policy_records.keep(found["tenant"], found["mission"], str(fields["step"]), [fields])


def _record(**fields: Any) -> None:
    """The same line the OpenClaw plugin writes. Never the tool's input: it can hold personal data."""
    logger.info(f"[tool-policy] {json.dumps({k: v for k, v in fields.items() if v is not None})}")


async def before_change(step: Dict[str, Any], what: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """For a step declared `late`: call it right before the change, and return its answer when there is one. None: go on.
    `what`: the change in a sentence, for the person who decides. The step runs again from its start once it is approved."""
    from guardianhub.agents.step_events import meta_for, tool_of
    return await check_step(tool_of(step), meta_for(step), str(step["step_id"]), step, now=True, what=what)


async def check_step(tool: str, meta: Dict[str, Any], step_id: str, step: Optional[Dict[str, Any]] = None, *,
                     now: bool = False, what: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Before a step the agent runs itself: None to go on, or the step's result when the mission may not do it. Every
    decision but a plain "allowed" is recorded; in shadow nothing is stopped. `ask` runs only on an approval on record
    (change_gate); without one the result is NEEDS_APPROVAL, and the step dispatcher asks for it. A step its agent put behind
    a gate of its own (agent_gates, `steps`) needs one always. `now`, `what`: see before_change."""
    from guardianhub.agents import agent_gates
    if tool in LOCKED_GATE_STEPS.get(_agent(), ()):
        _record(where="step", tool=tool, step=step_id, decision="locked_gate")
        return None
    gate = agent_gates.for_step(tool)
    try:
        found = await of_mission(without_rules=bool(gate))
    except Exception as e:
        _record(where="step", tool=tool, step=step_id, decision="refused" if gate else "not_checked", why=type(e).__name__)
        return _not_allowed(step_id, "it needs an approval, and its mission could not be read") if gate else None
    if gate:
        if not found:
            return _not_allowed(step_id, "it needs an approval, and there is no mission to ask one for")
        rule = found["policy"]
        forbidden = rule.get("mode") == "enforce" and decide(rule, needs_of(tool, meta), tools_of(rule, _agent()).get(tool))["decision"] == "never"
        if not forbidden:
            return await _approved_or_asked(found, tool, meta, step or {"step_id": step_id}, [], "agent", gate)
    if not found:
        return None
    policy = found["policy"]
    if policy.get("mode") not in MODES:             # tool-registry could not read the rules it holds
        await _kept(found, where="step", tool=tool, step=step_id, decision="not_checked", why="rules unreadable")
        return None
    sandboxed = tool in _SANDBOXED
    d = decide(policy, needs_of(tool, meta), tools_of(policy, _agent()).get(tool), sandboxed)
    if d["decision"] == "allow" or (d["decision"] == "ask" and tool in _LATE and not now):
        return None
    enforce = policy.get("mode") == "enforce"
    if enforce and d["decision"] == "ask" and step:
        needs = [n for n in needs_of(tool, meta) or [] if d["level"] == "tool" or _value(policy, n, sandboxed) == "ask"]
        return await _approved_or_asked(found, tool, meta, step, needs, d["level"], what=what)
    await _kept(found, where="step", purpose=found["purpose"], tool=tool, step=step_id,
                mode=policy.get("mode"), rule=d["decision"], abilities=[d["ability"]] if d["ability"] else [],
                level=d["level"], decision="refused" if enforce else "would_refuse")
    if not enforce:
        return None
    why = (f"no rule covers the tool {tool}" if d["decision"] == "undeclared"
           else f"an administrator set the tool {tool} to never" if d["level"] == "tool" and d["decision"] == "never"
           else f"{d['ability'] or tool} needs a person's approval, and there is none on record" if d["decision"] == "ask"
           else f"{d['ability']} is not allowed for this mission (set by: {d['level']})")
    return {"attained": False, "step_id": step_id, "status": NOT_ALLOWED, "error": f"Not allowed: {why}",
            "data": {"status": NOT_ALLOWED, "reason": why, "ability": d["ability"], "level": d["level"]}}


def _not_allowed(step_id: str, why: str) -> Dict[str, Any]:
    return {"attained": False, "step_id": step_id, "status": NOT_ALLOWED, "error": f"Not allowed: {why}",
            "data": {"status": NOT_ALLOWED, "reason": why}}


async def _approved_or_asked(found: Dict[str, Any], tool: str, meta: Dict[str, Any], step: Dict[str, Any], needs: List[str],
                             level: Optional[str], gate: Optional[Dict[str, Any]] = None,
                             what: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """None when a person approved exactly this step and nobody has used it: it is marked used before the step runs. An
    administrator's "Apply fix" counts as well, for the change it named; not at a gate where a step always waits."""
    from datetime import datetime, timezone

    from guardianhub.agents import agent_gates, change_gate
    from guardianhub.agents.mission_ledger import MissionLedgerClient
    mission, step_id = found["mission"], str(step.get("step_id"))
    says = {"where": "step", "mission": mission, "purpose": found["purpose"], "tool": tool, "step": step_id, "mode": "enforce",
            "rule": "ask", "abilities": needs, "level": level}

    async def no(why: str, status: str = NOT_ALLOWED, **data: Any) -> Dict[str, Any]:
        if status == NOT_ALLOWED:
            await _kept(found, **{k: v for k, v in says.items() if k != "mission"}, decision="refused")
        else:
            _record(**says, decision="waits")
        return {"attained": False, "step_id": step_id, "status": status, "error": f"Not allowed: {why}" if status == NOT_ALLOWED else why,
                "data": {"status": status, "reason": why, "ability": needs[0] if needs else None, "level": level, **data}}
    always, gate = bool(gate), gate or agent_gates.for_abilities(needs)
    if not gate:
        return await no(f"{' and '.join(needs) or tool} needs a person's approval, and this agent has no gate for it")
    try:
        ledger = MissionLedgerClient(found["tenant"])
        row = await ledger.find_step(mission, change_gate.RECORD + step_id)
        record = (row or {}).get("data")
        stands = change_gate.standing(record, mission, tool, step)
        if stands == "approved":
            await ledger.put_step(mission, change_gate.RECORD + step_id, status="COMPLETED", attained=True, agent_name="operator",
                                  step_name="Decision on a change", summary=f"{tool}: approved by {record['approved_by']}; used",
                                  data={**record, "claimed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            _record(**says, decision="approved")
            return None
        if stands == "none" and not always:
            given = ((await ledger.find_step(mission, change_gate.APPROVED_STEP)) or {}).get("data")
            if change_gate.given_before(given, mission, tool, step, gate.get("together") if isinstance(gate, dict) else None):
                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                await ledger.put_step(mission, change_gate.RECORD + step_id, status="COMPLETED", attained=True, agent_name="operator",
                                      step_name="Decision on a change", summary=f"{tool}: approved by {given['approved_by']} with Apply fix; used",
                                      data={**change_gate.record_given(given, mission, tool, step), "claimed_at": now})
                _record(**says, decision="approved")
                return None
    except Exception as e:
        return await no(f"the approval could not be checked ({type(e).__name__})")
    if stands == "rejected":
        return await no(f"rejected by {record['rejected_by']}" if record.get("rejected_by") else "nobody approved it in time")
    return await no("it waits for a person's approval", change_gate.NEEDS_APPROVAL,
              request=change_gate.request_of(tool, step, needs, level, meta, used_before=stands == "used", gate=gate, what=what))


async def bind(call: Callable[..., Awaitable[Dict[str, Any]]], session_key: str) -> None:
    """Tells the plugin which mission and rules an OpenClaw session has, before anything is sent to it. A session
    without a mission is not bound: OpenClaw's own rules hold for it, as they do under every mission's.

    Raises PolicyNotApplied when the rules must be enforced and the plugin did not take them. In shadow it goes on."""
    try:
        found = await of_mission()
    except Exception as e:
        # The plugin then goes by its own mode: in enforce it refuses what needs an ability
        found = {"mission": None, "purpose": None, "policy": {"mode": "unknown", "abilities": {}, "set_by": {}}}
        logger.warning(f"⚠️ [TOOL_POLICY] {session_key}: the mission's rules could not be read: {type(e).__name__}")
    if not found:
        return
    policy, problem = found["policy"], None
    params = {"sessionKey": session_key, "mission": found["mission"], "purpose": found["purpose"],
              "mode": policy["mode"], "abilities": policy["abilities"], "setBy": policy.get("set_by") or {}}
    # The agent's rules hold in the sessions of its helpers too (aiops-fixer), which have names of their own in OpenClaw
    tools = tools_of(policy, _agent())
    if tools:
        params["tools"] = tools
    for attempt in range(BIND_TRIES):
        if attempt:
            await asyncio.sleep(BIND_WAIT_S)         # a gateway that just started answers before its plugins are there
        try:
            answer = await call(BIND, params) or {}
            if answer.get("ok"):
                return
            problem = str(answer.get("error") or "no answer")[:200]
        except Exception as e:
            problem = f"{type(e).__name__}: {str(e)[:160]}"
        if policy["mode"] != "enforce":
            break                                    # only recorded: not worth a wait
    if policy["mode"] == "enforce":
        raise PolicyNotApplied(f"OpenClaw did not take this mission's rules: {problem}")
    logger.warning(f"⚠️ [TOOL_POLICY] {session_key}: OpenClaw did not take the mission's rules: {problem}")
