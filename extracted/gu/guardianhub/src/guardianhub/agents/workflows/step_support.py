"""
Verified steps and peer support for mission steps (runs inside an agent's intervention workflow).

    from guardianhub.agents.workflows.step_support import run_step_with_support

    for step in batch_steps:
        tasks.append(run_step_with_support(dispatch_akshi_step, step, isolated_board, request))

The gate reads evidence in a fixed order (design: "Verifiable steps and recruitment gates"):
  1. verdict from the tool's step check (guardianhub.agents.checks): GREEN done, RED needs help
  2. no check declared (UNCHECKED): the confidence default (report/data confidence, else 0 if not
     attained, 0.3 if empty data, else 1.0) below support_confidence_threshold (0.5)
  3. model confidence is never the deciding input for a step that has a check

Help: the SUPPORT activity (SpecialistBase.recruit_specialist_support -> A2AClient.recruit_ranger)
finds a helper by capability in Consul (web-research by default) and calls its `consult` tool.
Findings are untrusted: stored as anchored_data["support:<step_id>"], never applied to gates,
approvals or tool arguments.

Retry lanes (the step's tier, from its check):
  RULE_GOVERNED_PRIMITIVE          retried up to max_attempts (default 1, at most 3)
  AUTONOMOUS_INFRASTRUCTURE_NODE   retried only if the plan step says retryable: true
  GOVERNED_HUMAN_APPROVAL          never retried automatically
  no tier (no check)               retried once if not attained (behaviour before checks)
Each retry gets anchored_data["return:<step_id>"] = {unit, verdict, reason, evidence, scope, help, attempt}.

Opt-in (step-support-opt-in-v1): a helper is recruited only for a step with tool_args.step_support: true, or in a
mission with metadata.step_support: true; tool_args.step_support false always skips it. The default helper does web
research, so recruiting puts the question (mission objective, step, failure reason) on public search engines.
request.metadata switches: step_support (default off), support_confidence_threshold (0.5),
support_specialty ("web-research docs-lookup"), max_attempts (1, capped at 3), a2a_hop (no support
when >= 1). Test only (honoured when test_mission is true): force_red_steps [step_id, ...] turns those
steps RED on their first run; support_dry_run resolves the helper and its tool without calling it.
"""
from datetime import timedelta
from typing import Any, Awaitable, Callable, Dict, List, Optional

from temporalio import workflow
from temporalio.common import RetryPolicy

from guardianhub.agents.workflows.utils import end_if_cancelled

with workflow.unsafe.imports_passed_through():
    from guardianhub.models.agent.contracts.support import SupportRequest
    from .agent_contract import ActivityRoles

DEFAULT_THRESHOLD = 0.5
DEFAULT_SPECIALTY = "web-research docs-lookup"
SUPPORT_TIMEOUT = timedelta(minutes=5)
MAX_ATTEMPTS_CAP = 3

READ_ONLY = "RULE_GOVERNED_PRIMITIVE"
AUTONOMOUS = "AUTONOMOUS_INFRASTRUCTURE_NODE"
HUMAN_GATED = "GOVERNED_HUMAN_APPROVAL"


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def step_confidence(report: Any) -> float:
    """0-1 confidence of a step report, used only for steps without a check."""
    data = _get(report, "data")
    for source in (report, data):
        value = _get(source, "confidence") if source is not None else None
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return max(0.0, min(float(value), 1.0))
    if _get(report, "attained") is False:
        return 0.0
    if data in (None, {}, [], ""):
        return 0.3
    return 1.0


def _short(value: Any, limit: int = 300) -> str:
    text = value if isinstance(value, str) else repr(value)
    return text if len(text) <= limit else text[:limit] + "..."


def _failed_rules(report: Any) -> List[Dict[str, Any]]:
    return (_get(report, "check") or {}).get("failed") or []


def _reason(report: Any) -> str:
    failed = _failed_rules(report)
    if failed:
        return "; ".join(str(f.get("reason")) for f in failed)
    data = _get(report, "data") or {}
    return str(_get(data, "reason") or _get(data, "error") or _get(report, "error")
               or ("the step did not attain its objective" if _get(report, "attained") is False
                   else "the step's output had low confidence"))


def _evidence(report: Any) -> str:
    failed = _failed_rules(report)
    return "; ".join(str(f.get("evidence")) for f in failed) if failed else ""


def needs_support(report: Any, metadata: Dict[str, Any], threshold: Optional[float] = None) -> bool:
    verdict = _get(report, "verdict")
    if verdict == "RED":
        return True
    if verdict == "GREEN":
        return False
    limit = threshold if threshold is not None else float(metadata.get("support_confidence_threshold", DEFAULT_THRESHOLD))
    return step_confidence(report) < limit


def _is_green(report: Any) -> bool:
    verdict = _get(report, "verdict")
    if verdict in ("GREEN", "RED"):
        return verdict == "GREEN"
    return _get(report, "attained") is not False


def _retry_allowed(report: Any, step: Dict[str, Any]) -> bool:
    tier = _get(report, "tier")
    if tier == HUMAN_GATED:
        return False
    if tier == AUTONOMOUS:
        return bool(step.get("retryable"))
    if tier == READ_ONLY:
        return True
    return _get(report, "attained") is False  # no check: behaviour before step checks


def _force_red(report: Any) -> Any:
    forced = {"rule": {"op": "forced"}, "reason": "forced by test", "evidence": ""}
    if isinstance(report, dict):
        return {**report, "verdict": "RED", "attained": False, "forced": True,
                "check": {"failed": [forced], "rules": (_get(report, "check") or {}).get("rules", 0)}}
    return report


def support_opted_in(step: Dict[str, Any], metadata: Dict[str, Any]) -> bool:
    """Whether a helper may be recruited for this step: only when the step (tool_args.step_support: true) or the
    mission (metadata.step_support: true) asks for it. A step's explicit false always wins."""
    args = step.get("tool_args") or step.get("action_input") or {}
    if args.get("step_support") is False:
        return False
    return args.get("step_support") is True or metadata.get("step_support") is True


def _question(step: Dict[str, Any], report: Any, request: Any) -> str:
    return (f"Mission objective: {_short(_get(request, 'sub_objective', ''), 200)}. "
            f"Step '{step.get('step_name') or step.get('step_id')}' (tool {step.get('tool_name')}) needs help: "
            f"{_short(_reason(report), 300)}. What information would settle this?")


async def _recruit(step: Dict[str, Any], report: Any, request: Any, metadata: Dict[str, Any]) -> Dict[str, Any]:
    step_id = step.get("step_id") or "step"
    question = _question(step, report, request)
    support_request = SupportRequest(
        session_id=_get(request, "session_id"),
        template_id=_get(request, "template_id") or "step_support",
        agent_name=_get(request, "agent_name") or "unknown",
        trace_id=_get(request, "trace_id"),
        metadata={"tenant_id": metadata.get("tenant_id"), "step_id": step_id, "a2a_hop": 1},
        target_specialty=metadata.get("support_specialty", DEFAULT_SPECIALTY),
        objective=question,
        priority="NORMAL",
        shared_context={
            "tool": "consult",
            "tool_args": {"question": question,
                          "context": {"step_name": step.get("step_name"), "tool_name": step.get("tool_name"),
                                      "requested_by": _get(request, "agent_name"), "step_id": step_id}},
            "session_id": _get(request, "session_id"),
            "dry_run": bool(metadata.get("test_mission") and metadata.get("support_dry_run")),
        },
    )
    outcome = await workflow.execute_activity(
        ActivityRoles.SUPPORT, arg=support_request,
        start_to_close_timeout=SUPPORT_TIMEOUT,
        retry_policy=RetryPolicy(maximum_attempts=2),
    )
    peer_meta = _get(outcome, "peer_metadata") or {}
    findings = _get(peer_meta, "result") if isinstance(_get(peer_meta, "result"), dict) else {}
    return {
        "peer": _get(outcome, "peer_name"),
        "status": _get(outcome, "recruitment_status"),
        "success": bool(_get(outcome, "success")),
        "question": question,
        "answer": findings.get("answer"),
        "confidence": findings.get("confidence"),
        "sources": findings.get("sources", []),
        "gaps": findings.get("gaps", []),
        "helper_verdict": findings.get("verdict", "UNCHECKED"),  # the helper's own step check
        "untrusted": True,
    }


async def run_step_with_support(
    dispatch: Callable[..., Awaitable[Any]],
    step: Any,
    board: Dict[str, Any],
    request: Any,
    threshold: Optional[float] = None,
) -> Any:
    report = await dispatch(step, board, request)

    # Missions started before these changes replay without them (determinism)
    if not workflow.patched("step-support-v1"):
        return report
    v2 = workflow.patched("step-support-v2")
    metadata = _get(request, "metadata") or {}
    step_dict = step.model_dump() if hasattr(step, "model_dump") else dict(step or {})
    step_id = step_dict.get("step_id") or "step"

    if v2 and metadata.get("test_mission") and step_id in (metadata.get("force_red_steps") or []):
        report = _force_red(report)
    if metadata.get("step_support") is False or int(metadata.get("a2a_hop") or 0) >= 1:
        return report
    # A step can opt out (tool_args.step_support: false) when a generic helper cannot add anything, e.g. an
    # investigation that already ran its own agent: web research on its RED verdict only costs an LLM call.
    if ((step_dict.get("tool_args") or step_dict.get("action_input") or {}).get("step_support")) is False:
        return report
    # Opt-in from step-support-opt-in-v1: a helper is recruited only for a step (or mission) that asks for one. The
    # helper (web research) puts the question on public search engines, and a failing housekeeping step sent its
    # mission text to Google and Brave every 5 minutes (Akshi prompt-sync, 2026-11-27).
    if workflow.patched("step-support-opt-in-v1") and not support_opted_in(step_dict, metadata):
        return report
    if not needs_support(report, metadata, threshold):
        return report

    workflow.logger.info(f"🤝 [STEP_SUPPORT] '{step_id}' {_get(report, 'verdict') or 'unchecked'}: "
                         f"{_short(_reason(report), 120)}; recruiting a helper")
    try:
        support = await _recruit(step_dict, report, request, metadata)
    except Exception as e:
        end_if_cancelled(e)
        workflow.logger.warning(f"⚠️ [STEP_SUPPORT] '{step_id}': recruitment failed ({e}); keeping the step result")
        return report
    # The outcome used to be visible only in Temporal history: who was recruited, how, and what came back
    workflow.logger.info(
        f"🤝 [STEP_SUPPORT] '{step_id}': helper={support.get('peer')} status={support.get('status')} "
        f"success={support.get('success')} helper_verdict={support.get('helper_verdict')} "
        f"answer={'yes' if support.get('answer') else 'no'} sources={len(support.get('sources') or [])}")
    support["step_verdict"] = _get(report, "verdict") or "UNCHECKED"
    support["step_reason"] = _short(_reason(report), 300)   # the failure before help (AAR constraints)
    support["forced"] = bool(_get(report, "forced"))
    support["step_confidence"] = step_confidence(report)
    board.setdefault("anchored_data", {})[f"support:{step_id}"] = support

    # Help counts only if the helper's own check passed (e.g. its answer cites a source it read);
    # a dry run has no answer, so it never triggers a retry.
    usable_help = support["success"] and bool(support["answer"]) and support["helper_verdict"] != "RED"
    if not (usable_help and not _is_green(report) and _retry_allowed(report, step_dict)):
        return {**report, "support": support} if isinstance(report, dict) else report

    attempts = max(1, min(int(metadata.get("max_attempts", 1)), MAX_ATTEMPTS_CAP)) if v2 else 1
    current = report
    for attempt in range(1, attempts + 1):
        if v2:
            board.setdefault("anchored_data", {})[f"return:{step_id}"] = {
                "unit": step_id, "verdict": _get(current, "verdict") or "NOT_ATTAINED",
                "reason": _short(_reason(current), 500), "evidence": _short(_evidence(current), 500),
                "scope": "re-run this step only; do not change other steps or tool arguments",
                "help": {"peer": support["peer"], "answer": support["answer"], "sources": support["sources"],
                         "untrusted": True},
                "attempt": attempt,
            }
        workflow.logger.info(f"🔁 [STEP_SUPPORT] '{step_id}': attempt {attempt}/{attempts} with {support['peer']}'s findings")
        current = await dispatch(step, board, request)
        if _is_green(current):
            break
    if isinstance(current, dict):
        return {**current, "support": support, "retried_with_support": True, "attempts": attempt}
    return current
