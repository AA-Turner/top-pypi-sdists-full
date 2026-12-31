import os
import re
import uuid
import json
import asyncio
from datetime import timedelta
from typing import Dict, Any, List, Optional
from temporalio import workflow
from temporalio.common import RetryPolicy

# Contract Imports
from guardianhub.models.agent.contracts.discovery import DiscoveryRequest, DiscoveryResponse
from guardianhub.models.agent.contracts.history import HistoryRequest, HistoryResponse
from guardianhub.models.agent.contracts.tactical import TacticalBundle, TacticalAuditReport
from guardianhub.models.agent.contracts.attainment import AttainmentCheck, AttainmentReport
from guardianhub.models.agent.contracts.debrief import SummaryBrief, IntelligenceReport
from guardianhub.models.agent.contracts.learning import AfterActionReport, LearningAnchor
from guardianhub.models.agent.contracts.completion import MissionManifest, CallbackAck, TacticalExecutionReport
from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID, X_USER_ID
from guardianhub import tenancy

# Centralized Lifecycle & Gate Schema Helpers
from guardianhub.agents.contracts.lifecycle import HandshakeSignals
from guardianhub.agents.lessons import find_key as _find_key
from guardianhub.agents.contracts.gateway_evaluator import CategoryGatewayResolver

from .agent_contract import ActivityRoles
from .plan_graph import PlanGraphError, validate_plan_edges
from . import runtime_gates
from . import budget_gate
from guardianhub.agents import eval_selection
from guardianhub.agents import governance
from guardianhub.agents import change_gate
from guardianhub.agents.plan_risk import describe
from .constants import get_activity_options
from .utils import end_if_cancelled, failure_reason, with_unfinished_steps
from guardianhub.config.settings import settings
from guardianhub.models.template.agent_plan import MacroPlan, MissionRequest
from guardianhub import get_logger

logger = get_logger(__name__)

# An objective that asks for a change to the system ("remediate", "restore", "deploy a playbook") is not met by a
# plan whose every step is a dry run: diagnosis alone is a partial result, not a success
_REMEDIATION_INTENT = re.compile(
    r"\b(remediat\w*|restor\w*|fix\w*|repair\w*|resolv\w*|mitigat\w*|patch\w*|deploy\w*|rollback|roll back|restart\w*)\b",
    re.IGNORECASE,
)


def _plan_steps(plan: Any) -> List[Any]:
    """Steps of a macro plan, whether it is a MacroPlan or the plain dict the proposal activity returns.
    getattr(plan, "steps") alone saw no steps on the dict, so the attainment check and the constraint
    learning edge both worked from an empty plan."""
    if isinstance(plan, dict):
        return list(plan.get("steps") or [])
    return list(getattr(plan, "steps", None) or [])


def _plan_is_empty(plan_dump: Any) -> bool:
    """A plan nothing can run: no steps and no gate it asks for (a gate-only plan, e.g. a preflight, is not empty)."""
    if not isinstance(plan_dump, dict):
        return False
    gates = plan_dump.get("enable_gates") or {}
    required = gates.get("required_gates") if isinstance(gates, dict) else None
    return not plan_dump.get("steps") and not required


def _remediation_not_performed(request: "MissionRequest") -> bool:
    """True when the objective asks for remediation but no plan step was allowed to change anything."""
    if not _REMEDIATION_INTENT.search(str(request.sub_objective or "")):
        return False
    steps = _plan_steps(request.macro_plan)
    if request.is_dry_run:
        return True
    return bool(steps) and all(
        (s.get("is_dry_run", False) if isinstance(s, dict) else getattr(s, "is_dry_run", False)) for s in steps
    )


def _read_only_mission(request: "MissionRequest") -> bool:
    """The mission's DNA forbids changes (safety constraint 'Read-Only'): whatever it does, nothing is remediated."""
    meta = request.metadata if isinstance(request.metadata, dict) else {}
    dna = meta.get("mission_dna") if isinstance(meta.get("mission_dna"), dict) else {}
    constraints = dna.get("safety_constraints") or meta.get("safety_constraints") or []
    if isinstance(constraints, str):
        constraints = [constraints]
    return any(str(c).strip().lower().replace("_", "-") in ("read-only", "readonly") for c in constraints)


def _diagnosis_only(request: "MissionRequest") -> bool:
    """
    An objective that asks for remediation, in a mission that cannot change anything: its read-only steps
    (inspect, investigate, verify, escalate) all attain, which scored 1.0 / COMPLETED / RESOLVED for a fault nobody
    touched, and Dhruv then treated every recurrence as a regression. Only dry runs counted before.
    """
    return bool(_REMEDIATION_INTENT.search(str(request.sub_objective or ""))) and _read_only_mission(request)


def _get_metadata(payload) -> dict:
    meta = payload.get("metadata") if isinstance(payload, dict) else getattr(payload, "metadata", None)
    return meta if isinstance(meta, dict) else {}


def _fingerprint_of(metadata) -> "str | None":
    """The incident's fault fingerprint, wherever the mission metadata carries it (lessons are keyed by it)."""
    fp = _find_key(metadata or {}, "fingerprint")
    return str(fp) if fp else None


@workflow.defn(name="SpecialistMissionWorkflow")
class SpecialistMissionWorkflow:
    def __init__(self):
        self.tenant_id = None
        # Mission ledger (tool registry): set when the mission is opened, used to close it
        self._ledger_tenant = None
        self._ledger_session = None
        self._constraint_ids: List[str] = []
        self._eval_wait_seconds = 90
        self._eval_late_wait_seconds = 600
        self._eval_requested: List[str] = []      # the evaluators chosen for this mission (eval_selection.py)
        # Budget (shadow, budget_gate.py): the furthest band reached, so each band is one timeline card
        self._budget_band = "ok"
        self._budget_request = None
        # 🎯 Ordered List of Gate Items
        self.gate_statuses: List[Dict[str, Any]] = []
        # Gate signals that land before the mission has loaded its gates are held here and replayed once it has
        self._gates_loaded = False
        self._early_gate_signals: List[Dict[str, Any]] = []
        self.active_category: str = "GENERAL_RECON"
        self.active_profile: str = "default"
        # A step waiting at a gate its agent declared (agents/agent_gates.py): one at a time
        self._change_lock = asyncio.Lock()
        self._mission_request: Optional[MissionRequest] = None

    # =====================================================================
    # 🔍 TEMPORAL QUERIES (class level: defined inside __init__ they were never registered)
    # =====================================================================

    @workflow.query(name="get_current_gates")
    def get_current_gates(self) -> List[Dict[str, Any]]:
        """Allows external HTTP services to inspect ordered gate states."""
        return self.gate_statuses

    @workflow.query(name="all_gates_cleared")
    def all_gates_cleared(self) -> bool:
        """Returns True if all required gates are strictly in 'APPROVED' state."""
        return all(item.get("status") == "APPROVED" for item in self.gate_statuses)

    @workflow.query(name="find_all_blocking_gates")
    def find_all_blocking_gates(self) -> List[Dict[str, Any]]:
        """Returns a list of all gate items currently blocking (status != APPROVED)."""
        return [item for item in self.gate_statuses if item.get("status") != "APPROVED"]

    # =====================================================================
    # ⚡ SIGNAL HANDLER
    # =====================================================================

    @workflow.signal(name="gate_update_signal")
    async def handle_gate_update(self, payload: Dict[str, Any]):
        print("[Workflow SIGNAL TRIGGERED] Processing gate update...")
        logger.info(f"[Workflow SIGNAL TRIGGERED] Processing gate update...: {payload}")

        gate = payload.get("gate")
        status = payload.get("status")
        actor = payload.get("actor")

        if not self._gates_loaded and workflow.patched("early-gate-signals-v1"):
            workflow.logger.info(f"⏸️ [GATE UPDATE SIGNAL] {gate}={status} arrived before gates were loaded; holding it")
            self._early_gate_signals.append(payload)
            return
        if change_gate.is_agent_gate(self.gate_statuses, gate):
            self._decide_change(payload)            # stricter than the other gates: it lets something change
            return
        sutram_base_url = payload.get("sutram_base_url")
        source_state = payload.get("sutram_source_state")
        gateway_status = "APPROVED" if (status == "APPROVED_BY_ENDUSER" and gate == "PROPOSAL") else status

        session_id = payload.get("session_id")
        current_tenant = payload.get("tenant_id")
        mission_request_id = payload.get("mission_request_id") or session_id

        sutram_base_url = settings.endpoints.get("SUTRAM_BASE_URL", "http://127.0.0.1:7002")
        sutram_call_back = settings.endpoints.SUTRAM_CHAT_CALLBACK
        sutram_resume = settings.endpoints.SUTRAM_CHAT_RESUME

        logger.info(f"[ GATE UPDATE SIGNALL] Check the sutram_base_url = {sutram_base_url} \n"
                    f" sutram_resume : {sutram_resume} \n"
                    f" sutram_call_back : {sutram_call_back}")


        callback_url = f"{sutram_base_url}{sutram_call_back}"
        resume_url = f"{sutram_base_url}{sutram_resume}"

        logger.info(f"[ GATE UPDATE SIGNAL ] Check the fully constructed urls \n"
                    f" resume_url : {resume_url} \n"
                    f" callback_url : {callback_url}")

        workflow.logger.info(f"[ GATE UPDATE SIGNAL ] Current Gate Status: {self.gate_statuses} \n"
                             f"Current Gate - {gate} \n"
                             f"Current gate status: {status} \n")

        token = X_TENANT_ID.set(current_tenant)

        # Update matching gate item in the ordered list
        updated_any = False
        for item in self.gate_statuses:
            # Match gate name and optional actor
            if item.get("gateway") == gate and item.get("status") != "APPROVED":
                gateway_actor = item.get("actor")
                if item.get("actor_expression") and actor and not payload.get("approval_checked"):
                    # A gate cleared by role (the gateway's runtime expression) takes a person's approval only from
                    # consent-management's clearance, which checked that person against the expression
                    workflow.logger.warn(
                        f"🛑 [GATE UPDATE SIGNAL] {actor} cannot clear {gate} here: it needs "
                        f"{item.get('actor_expression')}, checked by consent-management's gateway clearance")
                    break
                if actor and gateway_actor != actor:
                    workflow.logger.warn(f"[GATE UPDATE SIGNAL] Could not clear gateway , Please amke sure you are trying from autrherized user \n"
                                         f"For current gate - {gate},{actor} is not autherized user \n"
                                         f"Please approve from  {gateway_actor} \n"
                                         f"Clearing these gates for now , Later only particular tenant admin should approve the gate")
                    #TODO  MultiTenant break, As we are removing this check any admin can approve the gate


                workflow.logger.info(f"[GATE UPDATE SIGNAL], For Gate - {gate}, Approving Actor - {actor},is valid approving \n"
                                     f"Approving agte - {gate} with Gateway status - {gateway_status}")

                #Commenting out only for debugging

                item["status"] = gateway_status
                updated_any = True
                if runtime_gates.is_runtime_gate(gate) and workflow.patched("runtime-risk-review-v1"):
                    item["decided_by"] = actor
                    item["reason"] = payload.get("reason")
                break
            elif item.get("gateway") == gate:
                workflow.logger.warn(
                    f"[GATE UPDATE SIGNAL] Gate ia already approved , Skipping further processing \n"
                    f"For current gate - {gate},status - {item.get('status')} \n")

        logger.info(f"[GATE UPDATE SIGNAL] Updated gate - {gate} ? : {updated_any}")

        if updated_any and runtime_gates.is_runtime_gate(gate) \
                and workflow.patched("runtime-risk-review-v1"):
            # A runtime gate: Sutram's graph is waiting on the specialist, not on this gate, so no callback; the
            # decision goes on the timeline and the waiting workflow carries on (_hold_for_risk_review)
            item = next((g for g in self.gate_statuses if isinstance(g, dict) and g.get("gateway") == gate), {})
            card_request = getattr(self, "_risk_request", None) or MissionRequest(
                session_id=session_id or "", mission_request_id=mission_request_id or "",
                template_id="STANDARD_RECON", agent_name="specialist-mission", sub_objective="Risk review",
                metadata={"tenant_id": self.tenant_id})
            await self._post_timeline(card_request, runtime_gates.timeline_event(
                item, gateway_status, actor=actor, reason=payload.get("reason")))
            await self._record_scores(session_id or card_request.session_id, [runtime_gates.decision_score(
                gateway_status, actor=actor, reason=payload.get("reason"))])
        elif updated_any:
            logger.info(f"[GATE UPDATE SIGNAL] Successfully updated gate status: {gate}, Processing callback \n")

            # 🟢 STREAM GATE STATUS UPDATE CARD TO SUTRAM STREAM
            safe_actor_name = actor if actor is not None else "tenantadmin.testing3@yantramops.com"
            dummy_request = MissionRequest(
                session_id=session_id,
                mission_request_id=mission_request_id,
                template_id=getattr(self, "active_profile", "STANDARD_RECON"),
                agent_name="specialist-mission",
                sub_objective=f"{gate} Gate Status Update",
                metadata={
                    "tenant_id": self.tenant_id,
                    "sutram_source_state": source_state,
                }
            )

            await self._stream_gate_status_notification(
                request=dummy_request,
                gate_name=gate,
                status=gateway_status,
                actor_name=safe_actor_name,
                custom_message=f"Gate '{gate}' was marked as {gateway_status} by {actor}."
            )

            agent_url = resume_url if gate == HandshakeSignals.IGNITION else callback_url
            handshake_status = HandshakeSignals.IGNITION.value if gate == HandshakeSignals.IGNITION else f"{gate}_{status}"

            blocked = [
                f"{i['gateway']}({i['actor']})"
                for i in self.gate_statuses
                if i.get('status') not in {"APPROVED", "COMPLETED"}
            ]

            # Calculate the count of remaining blocked gates
            remaining_count = len(blocked)

            # Convert the list to a pretty-printed JSON array
            pretty_blocked = json.dumps(blocked, indent=4)

            # Log both the count and the formatted JSON
            workflow.logger.info(
                f"⏳ [GATEKEEPER SIGNAL] Updated {gate}. Remaining: {remaining_count}. Currently waiting on:\n{pretty_blocked}")

            payload_data = {
                "source": f"From : SDK : GateUpdateSignal, Tenant: {self.tenant_id}",
                "sutram_source_state": source_state,
                "session_id": session_id,
                "mission_request_id": mission_request_id,
                "gate": gate,
                "actor": actor,
                "gate_status": status,
                "status": status,
                "handshake_status": handshake_status
            }

            discord_payload = {
                "username": "Sutram Orchestrator",
                "embeds": [{
                    "title": f"Gate Update: {gate}",
                    "description": f"Gate {gate} updated to {status} by {actor or 'System'}",
                    "color": 0x3498db,
                    "footer": {"text": f"Session: {session_id} | YantramOps"}
                }]
            }

            await workflow.execute_activity(
                "transmit_proposal_ready_notification",
                arg={
                    "session_id": session_id,
                    "callback_url": agent_url,
                    "tenant_id": self.tenant_id,
                    "callback_payload": payload_data,
                    "discord_payload": discord_payload
                },
                start_to_close_timeout=timedelta(seconds=45)
            )
        elif not self.gate_statuses:
            # Missions without gates still receive the IGNITION handshake: nothing to clear, not an error
            workflow.logger.info(f"[GATE UPDATE SIGNAL] {gate}={status}: this mission has no gates; nothing to update")
        elif not any(item.get("gateway") == gate for item in self.gate_statuses if isinstance(item, dict)):
            workflow.logger.warn(f"[ GATE UPDATE SIGNALL] Could not find gate - {gate} in current gateways : {self.gate_statuses} \n"
                                 f" We do not have upsert gates from GATE UPDATE SIGNAL")


    # =====================================================================
    # 🟢 DYNAMIC GATE SYNCHRONIZATION HELPER
    # =====================================================================

    def _sync_dynamic_gates(self, enable_gates: Dict[str, Any]):
        """
        Extracts required_gates / gate_statuses from MacroPlan's enable_gates dictionary
        and updates the status of existing gates in self.gate_statuses dynamically.
        No new gates are inserted.
        """
        workflow.logger.info(
            f"➕ [DYNAMIC GATE SYNCHRONIZED] START | enable_gates: {enable_gates}"
        )

        incoming_gates = (
                enable_gates.get("required_gates") or
                enable_gates.get("gate_statuses") or
                []
        )
        if not incoming_gates:
            return

        # Build a lookup dictionary mapping uppercase gateway names to their dict references
        # Example: {"EMPLOYEE_ONBOARDING": gate_dict_ref}
        existing_gates_map = {
            str(item.get("gateway")).upper(): item
            for item in self.gate_statuses
            if isinstance(item, dict) and item.get("gateway")
        }

        for gate_entry in incoming_gates:
            if not isinstance(gate_entry, dict):
                continue

            # Extract gateway identifier and incoming status
            incoming_gate_name = str(gate_entry.get("gateway") or gate_entry.get("Gateway") or "").upper()
            incoming_status = gate_entry.get("status") or gate_entry.get("Status")

            # Only update if the gate already exists in self.gate_statuses
            if change_gate.is_agent_gate(self.gate_statuses, incoming_gate_name):
                workflow.logger.warning(f"🛑 [{incoming_gate_name}] a plan cannot decide a change: ignored")
                continue
            if incoming_gate_name in existing_gates_map and incoming_status:
                existing_item = existing_gates_map[incoming_gate_name]

                # Optional: Enforce state machine progression (e.g., prevent backward status updates)
                # if is_valid_state_transition(existing_item.get("status"), incoming_status):

                existing_item["status"] = incoming_status
                existing_item["Status"] = incoming_status

                # Optionally update message/actor if provided in incoming gate
                if "message" in gate_entry:
                    existing_item["message"] = gate_entry["message"]
                if "actor" in gate_entry:
                    existing_item["actor"] = gate_entry["actor"]

                workflow.logger.info(
                    f"✅ [DYNAMIC GATE UPDATED] Gate '{incoming_gate_name}' status updated to '{incoming_status}'"
                )

    # =====================================================================
    # 🚀 WORKFLOW RUN EXECUTION
    # =====================================================================

    @workflow.run
    async def run(self, input_payload: Any) -> Dict[str, Any]:
        """Mission lifecycle, bracketed by the mission ledger (open at start, final status at the end)."""
        # The mission's user travels to every activity (header x-user-id): managed prompts read their persona
        user_id = _find_key(_get_metadata(input_payload), "user_id", depth=1)
        if user_id:
            X_USER_ID.set(str(user_id))
        try:
            result = await self._run_mission(input_payload)
        except Exception as e:
            end_if_cancelled(e)
            await self._ledger_close("FAILED", f"{type(e).__name__}: {e}")
            raise
        status = str((result or {}).get("status") or "COMPLETED").upper()
        # The mission sidebar knows COMPLETED / FAILED / HEALTHY_EQUILIBRIUM / CANCELLED as final states
        if status == "PARTIAL":
            await self._ledger_close("COMPLETED", "Partial success: not every plan step attained its objective")
        elif status == "HALTED":
            by = "the planner" if (result or {}).get("halted_by") == "planner" else "tactical audit"
            await self._ledger_close("FAILED", f"Halted by {by}: {(result or {}).get('reason', '')}")
        else:
            await self._ledger_close(status)
        await self._check_budget(self._budget_request, "end", final=True)
        await self._collect_evaluations()
        return result

    async def _post_timeline(self, request: MissionRequest, event: Dict[str, Any]) -> None:
        """One card on the mission's timeline (best effort: a failed post never stops the mission)."""
        try:
            await workflow.execute_activity(
                "post_mission_events",
                arg={"session_id": request.session_id, "tenant_id": self.tenant_id,
                     "base_url": request.sutram_base_url, "events": [event]},
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [RISK_REVIEW] timeline card not posted: {type(e).__name__}: {e}")

    async def _check_budget(self, request: Optional[MissionRequest], checkpoint: str,
                            final: bool = False) -> Optional[Dict[str, Any]]:
        """The mission's LLM usage against its budget (shadow: never holds). A band reached for the first time is a
        timeline card; the final check writes lifecycle.usage and the budget.used score. Best effort."""
        if not self._ledger_tenant or request is None or not workflow.patched("budget-shadow-v1"):
            return None
        self._budget_request = request
        try:
            check = await workflow.execute_activity(
                "check_mission_budget",
                arg={"tenant_id": self._ledger_tenant, "session_id": self._ledger_session,
                     "metadata": governance.for_agents(request.metadata),
                     "checkpoint": checkpoint, "final": final},
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(maximum_attempts=2),
            )
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [BUDGET] check at {checkpoint} failed: {type(e).__name__}: {e}")
            return None
        band = (check or {}).get("band")
        if band and budget_gate.worse(band, self._budget_band):
            self._budget_band = band
            workflow.logger.warning(f"💰 [BUDGET] {request.session_id}: {band} at {checkpoint}"
                                    f"{'' if (check or {}).get('hold') else ' (shadow)'}")
            await self._post_timeline(request, budget_gate.timeline_event(check, checkpoint))
        return check

    async def _enforce_budget(self, request: Optional[MissionRequest], checkpoint: str):
        """The budget check; over the limit on an enforcing policy with budget.on_over=hold, a RUNTIME_BUDGET hold.
        None to go on; the HALTED result when the hold is rejected."""
        check = await self._check_budget(request, checkpoint)
        if not check or not check.get("hold") or request is None or not workflow.patched("budget-hold-v1"):
            return None
        if getattr(self, "_budget_approved", False):
            return None          # one approval covers the rest of the run
        item = runtime_gates.runtime_hold_gate(
            runtime_gates.BUDGET_GATE,
            f"Held for budget review: {budget_gate.summary(check)} at {checkpoint}. Approve to go on, or reject to "
            f"stop the mission.",
            {"checkpoint": checkpoint, "band": check.get("band"), "ratio": check.get("ratio"),
             "usage": check.get("usage"), "limits": check.get("limits"), "profile": check.get("profile")},
            request.metadata, runtime_gates.staged_approver(self.gate_statuses))
        held = await self._hold_for_review(request, item, "budget review")
        if held is None:
            self._budget_approved = True
        return held

    async def _record_scores(self, session_id: Optional[str], scores: List[Dict[str, Any]]) -> None:
        """Gate decisions as scores on the mission's Langfuse trace (best effort; replays skip the call)."""
        if not session_id or not scores or not workflow.patched("gate-scores-v1"):
            return
        try:
            await workflow.execute_activity(
                "record_mission_scores",
                arg={"session_id": session_id, "tenant_id": getattr(self, "_ledger_tenant", None) or self.tenant_id,
                     "scores": scores},
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(maximum_attempts=2),
            )
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [SCORES] gate scores not recorded: {type(e).__name__}: {e}")

    async def _tactical_audit(self, request: MissionRequest, activity_name: Any, bundle: TacticalBundle) -> Any:
        """The safety audit's report. While its model cannot be reached it is asked again after a wait
        (runtime_gates.audit_retry_minutes); when the time is up the failed report is returned, and held."""
        async def ask():
            return await workflow.execute_activity(activity_name, arg=bundle,
                                                   **get_activity_options(ActivityRoles.TACTICAL))

        audit = await ask()
        if not runtime_gates.audit_unavailable(audit) or not workflow.patched("risk-check-retry-v1"):
            return audit
        started, retries = workflow.now(), 0

        def waited() -> float:
            return (workflow.now() - started).total_seconds() / 60

        await self._post_timeline(request, runtime_gates.audit_wait_event(0, 0, "waiting"))
        while runtime_gates.audit_unavailable(audit):
            minutes = runtime_gates.audit_retry_minutes(retries, waited(), request.metadata,
                                                        workflow.random().random())
            if minutes is None:
                break
            workflow.logger.warning(f"⏳ [TACTICAL] {request.session_id}: the model is not answering; "
                                    f"audit retry {retries + 1} in {minutes:.0f} min")
            await workflow.sleep(timedelta(minutes=minutes))
            retries += 1
            audit = await ask()
        await self._post_timeline(request, runtime_gates.audit_wait_event(
            retries, waited(), "gave_up" if runtime_gates.audit_unavailable(audit) else "answered"))
        return audit

    async def _hold_for_risk_review(self, request: MissionRequest, decision: Any, risk_score: Any,
                                    justification: Any, error_message: str, rules: str = ""):
        """Adds the RISK_REVIEW gate and waits for its approver (gate_update_signal, through consent-management's
        clearance). None when approved; the HALTED result when rejected or when nobody decides in time."""
        item = runtime_gates.risk_review_gate(decision, risk_score, justification, error_message, request.metadata,
                                              runtime_gates.staged_approver(self.gate_statuses), rules)
        return await self._hold_for_review(request, item, "risk review")

    async def _plan_rules(self, request: MissionRequest) -> str:
        """The fixed rules the plan meets, in words; "" for none. Every agent's plan is checked, also when the agent
        replaces the safety audit. A check that cannot run holds the plan."""
        if not workflow.patched("plan-rules-v1"):
            return ""
        steps = getattr(request.macro_plan, "steps", None) or []
        try:
            out = await workflow.execute_activity(
                "check_plan_rules", arg={"steps": [s.model_dump() if hasattr(s, "model_dump") else s for s in steps]},
                start_to_close_timeout=timedelta(seconds=30), retry_policy=RetryPolicy(maximum_attempts=3))
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [PLAN_RULES] {type(e).__name__}: {e}")
            return "the fixed rules could not be checked"
        return describe(out.get("hits") or [])

    async def _hold_for_review(self, request: MissionRequest, item: Dict[str, Any], what: str):
        """A runtime gate (risk, budget or plan review): added to the gates, a timeline card, then a wait for its
        approver. None when approved; the HALTED result when rejected or when nobody decides in time."""
        gateway = str(item.get("gateway") or runtime_gates.RISK_GATE).upper()
        self.gate_statuses = [g for g in self.gate_statuses
                              if not (isinstance(g, dict) and str(g.get("gateway") or "").upper() == gateway)] + [item]
        self._risk_request = request
        workflow.logger.warning(f"⏸️ [{gateway}] {request.session_id}: {item['message']}")
        await self._post_timeline(request, runtime_gates.timeline_event(item, "PENDING"))
        hours = item["evidence"]["review_hours"]
        try:
            await workflow.wait_condition(lambda: str(item.get("status") or "").upper() in runtime_gates.DECIDED,
                                          timeout=timedelta(hours=hours))
        except asyncio.TimeoutError:
            item["status"] = "REJECTED"
            item["reason"] = f"no decision within {hours:g} h"
            await self._post_timeline(request, runtime_gates.timeline_event(item, "REJECTED",
                                                                            reason=item["reason"]))
            await self._record_scores(request.session_id, [runtime_gates.decision_score(
                "REJECTED", reason=item["reason"], timed_out=True)])
        if str(item.get("status") or "").upper() == "REJECTED":
            who = item.get("decided_by")
            why = item.get("reason")
            return {"status": "HALTED", "mission_id": request.session_id,
                    "reason": f"Rejected at {what}{f' by {who}' if who else ''}{f': {why}' if why else ''}"}
        workflow.logger.info(f"▶️ [{gateway}] {request.session_id}: approved by {item.get('decided_by')}")
        return None

    # ---------------------------------------------------------------- the agent's own gates
    def _decide_change(self, payload: Dict[str, Any]) -> None:
        item = next((g for g in self.gate_statuses if isinstance(g, dict) and g.get("approval_id")
                     and g.get("gateway") == str(payload.get("gate") or "").strip().upper() and g.get("status") == "PENDING"), None)
        problem = change_gate.decision_problem(item, payload)
        if problem:
            workflow.logger.warning(f"🛑 [CHANGE] decision not taken: {problem}")
            return
        item["decided_by"], item["reason"] = payload["actor"], payload.get("reason")
        item["status"] = payload["status"]

    @workflow.signal(name="change_request_signal")
    async def handle_change_request(self, payload: Dict[str, Any]):
        """A step of this mission waits for a person (workflows/change_request.py): hold, decide, answer it."""
        try:
            answer = await self._hold_change(payload.get("request") or {}, str(payload.get("approval_id") or ""))
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [CHANGE] {type(e).__name__}: {e}")
            answer = {"approved": False, "why": "the approval could not be asked for"}
        try:
            await workflow.get_external_workflow_handle(str(payload.get("reply_to"))).signal(str(payload.get("reply")), answer)
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [CHANGE] the waiting step is gone: {type(e).__name__}")

    async def _hold_change(self, asked: Dict[str, Any], approval_id: str) -> Dict[str, Any]:
        """One change, one person's decision. Without a gate its agent declared, nothing changes."""
        request, (gate, wrong) = self._mission_request, change_gate.gate_of(asked)
        if not (request and asked.get("fingerprint") and approval_id):
            return {"approved": False, "why": "the approval could not be asked for"}
        if gate and any(isinstance(g, dict) and str(g.get("gateway") or "").upper() == gate["gateway"] and not g.get("approval_id")
                        for g in self.gate_statuses):
            gate, wrong = None, f"{gate['gateway']} is a gate this mission started with, not the agent's"
        if not gate:
            return {"approved": False, "why": f"it needs a person's approval, and it could not be asked for: {wrong}"}
        async with self._change_lock:
            hours = runtime_gates.thresholds(request.metadata)["review_hours"]
            item = change_gate.gate_item(gate, asked, approval_id, hours)
            self.gate_statuses = [g for g in self.gate_statuses
                                  if not (isinstance(g, dict) and g.get("gateway") == gate["gateway"])] + [item]
            workflow.logger.warning(f"⏸️ [{gate['gateway']}] {request.session_id}: {asked.get('tool')} waits for a person")
            await self._post_timeline(request, runtime_gates.timeline_event(item, "PENDING"))
            timed_out = False
            try:
                await workflow.wait_condition(lambda: item["status"] in (change_gate.APPROVED, change_gate.REJECTED),
                                              timeout=timedelta(hours=hours))
            except asyncio.TimeoutError:
                timed_out = True
                item["status"], item["reason"] = change_gate.REJECTED, f"nobody decided within {hours:g} h"
            recorded = await self._record_change(request, item, asked)
            answer = change_gate.answer_of(item, recorded)
            await self._post_timeline(request, runtime_gates.timeline_event(
                item, item["status"], actor=item.get("decided_by"), reason=answer["why"] or item.get("reason")))
            await self._record_scores(request.session_id, [{**runtime_gates.decision_score(
                item["status"], actor=item.get("decided_by"), reason=item.get("reason"), timed_out=timed_out),
                "name": f"gate.{gate['gateway'].lower()}.decision"}])
            return answer

    async def _record_change(self, request: MissionRequest, item: Dict[str, Any], asked: Dict[str, Any]) -> bool:
        """The decision in the mission ledger, where the step looks for it. Without the record nothing may change."""
        try:
            done = await workflow.execute_activity(
                "record_change_decision",
                arg={"tenant_id": self._ledger_tenant or self.tenant_id, "session_id": request.session_id,
                     "record": change_gate.record_of(item, asked, request.session_id, workflow.now().isoformat(timespec="seconds"))},
                start_to_close_timeout=timedelta(seconds=30), retry_policy=RetryPolicy(maximum_attempts=5))
            return bool((done or {}).get("recorded"))
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [CHANGE] decision not recorded: {type(e).__name__}")
            return False

    async def _collect_evaluations(self) -> None:
        """Langfuse evaluators score the mission trace asynchronously: wait, then record their scores."""
        if not self._ledger_tenant or not workflow.patched("evaluations-v1"):
            return
        wait = max(0, min(int(self._eval_wait_seconds), 900))
        if wait:
            await workflow.sleep(timedelta(seconds=wait))
        first = await self._read_evaluations({})
        # Judges on local models can take longer than the first wait: read once more later. That read rewrites the
        # ledger row only when it finds more evaluator scores (a Langfuse hiccup never erases the first read)
        if first is None or not first.get("traced") or not workflow.patched("evaluations-late-v1"):
            return
        late = max(0, min(int(self._eval_late_wait_seconds), 3600))
        if not late:
            return
        await workflow.sleep(timedelta(seconds=late))
        # An unreadable first read (-1): any later answer replaces its row, also one without evaluator scores
        previous = -1 if first.get("unreadable") else len(first.get("evaluator_scores") or [])
        await self._read_evaluations({"previous_count": previous, "late": True})

    async def _read_evaluations(self, extra: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            return await workflow.execute_activity(
                "collect_mission_evaluations",
                arg={"tenant_id": self._ledger_tenant, "session_id": self._ledger_session,
                     "requested": list(getattr(self, "_eval_requested", []) or []), **extra},
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=2),
            )
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [EVAL] collection failed: {e}")
            return None

    async def _ledger_call(self, activity_name: str, payload: Dict[str, Any]) -> None:
        """Ledger I/O runs in activities; a ledger failure never fails the mission."""
        try:
            await workflow.execute_activity(
                activity_name, arg=payload,
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.warning(f"⚠️ [LEDGER] {activity_name} failed: {e}")

    async def _ledger_open(self, request: MissionRequest) -> None:
        # workflow.patched: missions started before this change replay without the ledger calls
        if not workflow.patched("lifecycle-ledger-v1"):
            return
        # The real tenant only (never self.tenant_id's "testing3" fallback): no tenant, no ledger row
        tenant_id = tenancy.current_tenant((request.metadata or {}).get("tenant_id"))
        if not tenant_id:
            return
        self._ledger_tenant, self._ledger_session = tenant_id, request.session_id
        # metadata.evaluation_wait_seconds: how long Langfuse evaluators get before scores are read (0 = no wait)
        self._eval_wait_seconds = int((request.metadata or {}).get("evaluation_wait_seconds", 90))
        # metadata.evaluation_late_wait_seconds: a second read this long after the first (0 = none; at most 3600)
        self._eval_late_wait_seconds = int((request.metadata or {}).get("evaluation_late_wait_seconds", 600))
        self._eval_requested = eval_selection.selected(request.metadata, request.session_id)
        mission_doc = request.model_dump(mode="json")
        mission_doc["metadata"] = {k: v for k, v in (request.metadata or {}).items() if k != "mission_board"}
        await self._ledger_call("mission_ledger_open", {
            "tenant_id": tenant_id,
            "mission": mission_doc,
            "step_count": len(_plan_steps(request.macro_plan)),
        })

    async def _ledger_close(self, status: str, error: str = None) -> None:
        if not self._ledger_tenant:
            return
        await self._ledger_call("mission_ledger_close", {
            "tenant_id": self._ledger_tenant, "session_id": self._ledger_session,
            "status": status, "error": error,
        })

    async def _run_mission(self, input_payload: Any) -> Dict[str, Any]:
        # 1. 🛡️ CONTRACT INGESTION
        workflow.logger.info(f" Current input for workflow: {str(input_payload)[:1500]}")
        try:
            raw_data = input_payload[0] if isinstance(input_payload, list) else input_payload
            request = MissionRequest.model_validate(raw_data)
        except Exception as e:
            workflow.logger.error(f"❌ [DENIED] Input Schema Violation: {str(e)}")
            raise

        workflow.set_signal_handler("gate_update_signal", self.handle_gate_update)

        # The request's tenant first (a scheduled run has no Temporal header), then baggage, header, namespace.
        # Set for the whole run: WorkerHeaderInterceptor stamps it on every activity and child workflow started.
        self.tenant_id = tenancy.current_tenant((request.metadata or {}).get("tenant_id"))
        if self.tenant_id:
            X_TENANT_ID.set(self.tenant_id)
        else:
            workflow.logger.warning(f"⚠️ [TENANT] {request.session_id}: no tenant in the request, header or namespace")
        await self._ledger_open(request)

        # 🎯 2. DYNAMIC GATE RESOLUTION (BASED ON CATEGORY & PROFILE)
        mission_dna = request.metadata.get("mission_dna") or {}
        gate_statuses = request.metadata.get("gate_statuses") or []
        self.gate_statuses = gate_statuses
        self._mission_request = request
        self._gates_loaded = True
        early_signals, self._early_gate_signals = self._early_gate_signals, []
        for held in early_signals:
            await self.handle_gate_update(held)

        # 🟢 Format gate statuses into a readable list of dictionaries
        formatted_gate_summary = [
            {
                "gate": item.get("gateway", "N/A"),
                "status": item.get("status", "N/A"),
                "actor": item.get("actor", "N/A")
            }
            if isinstance(item, dict)
            else {"gate": item, "status": "UNKNOWN", "actor": "N/A"}
            for item in self.gate_statuses
        ]

        workflow.logger.info(
            f"🎯 Dynamic Gates Loaded:\n {json.dumps(formatted_gate_summary, indent=2)}"
        )

        # =====================================================================
        # 🟢 MISSION BOARD IN-FLIGHT STATE ACCUMULATOR INITIALIZATION
        # =====================================================================

        if not isinstance(request.metadata, dict):
            request.metadata = {}

        mission_board = request.metadata.setdefault("mission_board", {})
        anchored_data = mission_board.setdefault("anchored_data", {})
        anchored_history = mission_board.setdefault("anchored_data_history", {})

        workflow.logger.info(
            f"🚀 [MISSION START] Session: {request.session_id} | "
            f"Agent: {request.agent_name} | Objective: {request.sub_objective}"
        )

        wf_settings = getattr(settings, "workflow_settings", None) or {}
        mapping = wf_settings.get("activity_mapping", {}) if isinstance(wf_settings, dict) else getattr(wf_settings,
                                                                                                        "activity_mapping",
                                                                                                        {})

        debug_mode = request.metadata.get("debug_mode", True)
        execution_results = []
        workflow.logger.debug(f"Activity mapping loaded with {len(mapping)} roles")

        # =====================================================================
        # 2. 📡 RECONNAISSANCE: The Eyes (Kurma)
        # =====================================================================
        workflow.logger.info(f"🔍 [RECON] Starting discovery for: {request.sub_objective}")
        intelligence: DiscoveryResponse = await workflow.execute_activity(
            mapping[ActivityRoles.RECON],
            arg=DiscoveryRequest(
                sub_objective=request.sub_objective,
                environment=request.metadata.get("environment", "production"),
                metadata=request.metadata,
                **request.technical_context
            ),
            **get_activity_options(ActivityRoles.RECON)
        )

        intel_dump = intelligence.model_dump() if hasattr(intelligence, "model_dump") else intelligence
        anchored_data["recon_discovery"] = intel_dump

        intel_meta = intel_dump.get("metadata", {})
        resolved_pod = intel_meta.get("target_pod")
        resolved_ns = intel_meta.get("namespace")
        golden_signals = intel_meta.get("golden_signals", {})

        if resolved_pod:
            request.metadata["target_pod"] = resolved_pod
            request.metadata["target_entities"] = resolved_pod
        if resolved_ns:
            request.metadata["namespace"] = resolved_ns
        if golden_signals:
            request.metadata["golden_signals"] = golden_signals

        workflow.logger.info(
            f"📌 [BOARD HYDRATED] RECON Anchored | "
            f"Pod: [{request.metadata.get('target_pod', 'N/A')}] | "
            f"Namespace: [{request.metadata.get('namespace', 'N/A')}] | "
            f"Facts: {len(intel_dump.get('facts', []))}"
        )

        # =====================================================================
        # 3. 📚 HISTORY: The Leela (Varaha)
        # =====================================================================
        workflow.logger.info(f"📚 [HISTORY] Retrieving past lessons for: {request.sub_objective}")
        past_lessons: HistoryResponse = await workflow.execute_activity(
            mapping[ActivityRoles.HISTORY],
            arg=HistoryRequest(
                search_query=request.sub_objective,
                limit=request.metadata.get("history_limit", 5),
                min_success_score=0.7,
                metadata=request.metadata,
                **request.technical_context
            ),
            **get_activity_options(ActivityRoles.HISTORY)
        )

        history_dump = past_lessons.model_dump() if hasattr(past_lessons, "model_dump") else past_lessons
        anchored_history["past_lessons"] = history_dump

        workflow.logger.info(
            f"📌 [BOARD HYDRATED] HISTORY Anchored | Lessons: {len(history_dump.get('lessons_discovered') or history_dump.get('lessons') or []) if isinstance(history_dump, dict) else 'N/A'}"
        )

        # Learning edge: ACTIVE constraints from past verdicts on this blueprint go to PROPOSAL as rules
        # (request.metadata["constraints"]), whichever PROPOSAL implementation the agent uses.
        self._constraint_ids = []
        if workflow.patched("learning-edge-v1") and request.template_id:
            try:
                constraints = await workflow.execute_activity(
                    "load_mission_constraints",
                    arg={"template_id": request.template_id, "tenant_id": (request.metadata or {}).get("tenant_id")},
                    start_to_close_timeout=timedelta(seconds=30),
                    retry_policy=RetryPolicy(maximum_attempts=2),
                ) or []
            except Exception as e:
                end_if_cancelled(e)
                workflow.logger.warning(f"⚠️ [CONSTRAINTS] load failed: {e}")
                constraints = []
            request.metadata["constraints"] = constraints
            self._constraint_ids = [c.get("bullet_id") for c in constraints if c.get("bullet_id")]
            anchored_history["constraints"] = constraints
            workflow.logger.info(f"🧠 [CONSTRAINTS] {len(constraints)} active constraint(s) for the planner")

        # Lessons: ACTIVE diagnoses from earlier runs of this fault, for PROPOSAL and the agent's steps
        # (request.metadata["lessons"]), whichever HISTORY implementation the agent uses
        if workflow.patched("learning-lessons-v1") and request.template_id:
            try:
                lessons = await workflow.execute_activity(
                    "load_mission_lessons",
                    arg={"template_id": request.template_id, "tenant_id": (request.metadata or {}).get("tenant_id"),
                         "fingerprint": _fingerprint_of(request.metadata)},
                    start_to_close_timeout=timedelta(seconds=30),
                    retry_policy=RetryPolicy(maximum_attempts=2),
                ) or []
            except Exception as e:
                end_if_cancelled(e)
                workflow.logger.warning(f"⚠️ [LESSONS] load failed: {e}")
                lessons = []
            request.metadata["lessons"] = lessons
            anchored_history["lessons"] = lessons
            workflow.logger.info(f"📘 [LESSONS] {len(lessons)} active lesson(s) for this fault")


        # =====================================================================
        # 4. 📋 PROPOSAL: The Architect (Generate Deterministic Plan)
        # =====================================================================
        workflow.logger.info(f"📋 [PROPOSAL] Generating mission plan with hydrated Golden Signals...")

        proposed_plan = await workflow.execute_activity(
            mapping[ActivityRoles.PROPOSAL],
            arg=request,
            **get_activity_options(ActivityRoles.PROPOSAL)
        )
        logger.info(f"Macro Plan from Proposal: {str(proposed_plan)[:1500]}")

        request.macro_plan = proposed_plan
        plan_dump = proposed_plan.model_dump() if hasattr(proposed_plan, "model_dump") else proposed_plan

        # Plan edges must match what steps read (plan_graph): add missing ones, drop self/dangling ones,
        # fail early on a cycle; unproven "and then" edges are only pruned when the mission opts in.
        if workflow.patched("plan-edges-v1") and isinstance(plan_dump, dict) and plan_dump.get("steps"):
            try:
                plan_dump, edge_report = validate_plan_edges(
                    plan_dump, prune_unproven=bool(request.metadata.get("prune_unproven_edges")))
            except PlanGraphError as e:
                workflow.logger.error(f"🛑 [PLAN] Invalid plan: {e}")
                return {"status": "HALTED", "mission_id": request.session_id, "reason": f"Invalid plan: {e}"}
            anchored_data["plan_edges"] = edge_report
            if edge_report.get("changed"):
                workflow.logger.info(f"🧭 [PLAN] Dependencies corrected: {edge_report}")
                proposed_plan = MacroPlan.model_validate(plan_dump)
                request.macro_plan = proposed_plan
            elif edge_report.get("unproven"):
                workflow.logger.info(f"🧭 [PLAN] {len(edge_report['unproven'])} unproven dependencies kept (report mode)")
        anchored_data["proposed_plan"] = plan_dump

        # No steps (the planner answered instead of planning, twice): stop with the reason, not an empty proposal
        # that nobody can approve (19 Dec, testing3, YO_Mission__1IHCM7F2C)
        if workflow.patched("empty-plan-halt-v1") and _plan_is_empty(plan_dump):
            workflow.logger.error(f"🛑 [PLAN] {request.agent_name}: the planner returned no steps; stopping")
            return {"status": "HALTED", "mission_id": request.session_id, "halted_by": "planner",
                    "reason": f"{request.agent_name} could not plan this mission: its planner returned no steps it can run"}

        # =====================================================================
        # 🟢 DYNAMIC GATE SYNCHRONIZATION FROM PROPOSED PLAN ENABLE_GATES
        # =====================================================================
        # Extract enable_gates directly from plan_dump or proposed_plan
        enable_gates = (
            plan_dump.get("enable_gates", {})
            if isinstance(plan_dump, dict)
            else getattr(proposed_plan, "enable_gates", {}) or {}
        )

        self._sync_dynamic_gates(enable_gates)

        # Plan confidence (runtime policy plan.min_confidence): below it, a RUNTIME_PLAN hold (enforce) or a card
        if workflow.patched("plan-confidence-v1") and isinstance(plan_dump, dict):
            pb = runtime_gates.plan_band(plan_dump.get("confidence_score"), request.metadata)
            if pb["band"] == "hold":
                item = runtime_gates.runtime_hold_gate(
                    runtime_gates.PLAN_GATE,
                    f"Held for plan review: the plan's confidence is {pb['confidence']:.2f}, below "
                    f"{pb['min_confidence']:.2f}. Approve to run it, or reject to stop the mission.",
                    {"confidence": pb["confidence"], "min_confidence": pb["min_confidence"],
                     "steps": len(plan_dump.get("steps") or [])},
                    request.metadata, runtime_gates.staged_approver(self.gate_statuses))
                if pb["enforce"]:
                    held = await self._hold_for_review(request, item, "plan review")
                    if held is not None:
                        return held
                else:
                    workflow.logger.warning(f"📉 [RUNTIME_PLAN] {request.session_id}: would hold (shadow)")
                    await self._post_timeline(request, {**runtime_gates.timeline_event(item, "PENDING"),
                                                        "status": "info",
                                                        "title": "Would hold for plan review (shadow)"})

        held = await self._enforce_budget(request, "planning")
        if held is not None:
            return held

        # =====================================================================
        # 5. 🛡️ TACTICAL AUDIT: The Safety Gate (Narasimha)
        # =====================================================================
        workflow.logger.info(f"⏳ [GATEKEEPER] Active gate states: {self.gate_statuses}")
        workflow.logger.info(
            f"🛡️ [TACTICAL] Running safety audit | Risk threshold: {runtime_gates.thresholds(request.metadata)['hold_at']}")

        audit = await self._tactical_audit(request, mapping[ActivityRoles.TACTICAL], TacticalBundle(
            proposed_plan=request.macro_plan,
            recon_intelligence=intelligence,
            history_intelligence=past_lessons,
            risk_threshold=runtime_gates.thresholds(request.metadata)["hold_at"],
            metadata=request.metadata,
            **request.technical_context
        ))

        workflow.logger.info(f"Audit report : {audit}")

        audit_score = getattr(audit, 'risk_score', audit.get('risk_score', 0.0) if isinstance(audit, dict) else 0.0)
        audit_decision = getattr(audit, 'decision',
                                 audit.get('decision', 'UNKNOWN') if isinstance(audit, dict) else 'UNKNOWN')
        suggested_bypass = audit.get('suggested_bypass') if isinstance(audit, dict) else getattr(audit,
                                                                                                 'suggested_bypass', {})

        workflow.logger.info(
            f"🛡️ [TACTICAL] Audit complete | Score: {audit_score} | Decision: {audit_decision} | Suggested Bypass: {suggested_bypass}")

        audit_justification = getattr(audit, 'justification',
                                      audit.get('justification', '') if isinstance(audit, dict) else '')
        audit_error_message = str(getattr(audit, 'error_message', None)
                                  or (audit.get('error_message') if isinstance(audit, dict) else '') or '')
        if workflow.patched("runtime-risk-review-v1"):
            # Runtime gates, step 1 (runtime_gates.py): a HALT in the hold band waits for a person instead of ending
            band = runtime_gates.audit_band(audit_decision, audit_score, audit_error_message, request.metadata)
            rules = await self._plan_rules(request)
            if rules and band == "proceed":
                band = "hold"
            workflow.logger.info(f"🛡️ [RISK_REVIEW] audit band: {band}{f' (rules: {rules})' if rules else ''}")
            await self._record_scores(request.session_id, [runtime_gates.audit_score(
                audit_decision, audit_score, audit_error_message, request.metadata, band)])
            if band == "hold":
                held = await self._hold_for_risk_review(request, audit_decision, audit_score, audit_justification,
                                                        audit_error_message, rules)
                if held is not None:
                    return held
                audit_decision = "PROCEED"      # approved: the plan runs
            elif band == "halt":
                audit_decision = "HALT"
            else:
                audit_decision = "PROCEED" if audit_decision == "HALT" else audit_decision

        if audit_decision == "HALT":
            workflow.logger.warning(
                f"🛑 [TACTICAL HALT] Mission Halted: {getattr(audit, 'justification', audit.get('justification', 'Unknown') if isinstance(audit, dict) else 'Unknown')}"
            )
            audit_error = str(getattr(audit, 'error_message', None)
                              or (audit.get('error_message') if isinstance(audit, dict) else '') or '')
            # The audit fails closed when it cannot run (no model answer): still a halt, but not a finding about the
            # plan, so it is not reported as a violation (10 Dec: three AIOps runs "violated" during a 429 burst)
            return {
                "status": "HALTED",
                "mission_id": request.session_id,
                "reason": ("Safety audit could not run: " + audit_error[len("LLM_AUDIT_FAILURE: "):][:300]
                           if audit_error.startswith("LLM_AUDIT_FAILURE") else "Safety Audit Violation")
            }

        if suggested_bypass:
            workflow.logger.info(f"🛡️ [TACTICAL] Applying suggested bypasses: {suggested_bypass}")
            for gate, state in suggested_bypass.items():
                if gate in self.gate_statuses:
                    self.gate_statuses[gate] = state

        workflow.logger.info("🛠️ [DEV_MODE] Force-opening cleared gates.")
        agent_name = request.agent_name

        # =====================================================================
        #  🚀 DISPATCHING GATE (SALARY & CONSENT)
        # =====================================================================

        # Dispatch Statutory Consent Child Workflow if CONSENT is in active gates for this category

        # 🟢 FIX 2: Filter blocking gates as dictionaries for the dispatcher
        #TODO - Actor is hardcoded here, we need to fetch it based on the gateway

        workflow.logger.info(f"⏳ [GATEKEEPER] Currently waiting on: {self.gate_statuses} | Agent: {request.agent_name}")

        # 🛡️ UNIFIED GATE DISPATCH CALLtFWE
        await self._dispatch_gate_interventions(request, self.gate_statuses)
        # =====================================================================
        #  🚀 DISPATCHING GATE (SALARY & CONSENT) COMPLETED
        # =====================================================================

        # =====================================================================
        # 6. 🚀 INTERVENTION: Delegate to Child Workflow (e.g. AkshiWorkflow)
        # =====================================================================


        # Trigger auto clearance evaluation
        args = {
            "session_id": request.session_id,
            "tenant_id": self.tenant_id
        }
        auto_cleared = await workflow.execute_activity(
            "evaluate_and_trigger_auto_clearance",
            arg=args,
            start_to_close_timeout=timedelta(seconds=20)
        )

        # 🟢 FIX 3: Safely evaluate wait condition on list of gate items
        await workflow.wait_condition(
            lambda: all(
                (item.get("status") if isinstance(item, dict) else "PENDING") in ["APPROVED", "COMPLETED"]
                for item in self.gate_statuses
            )
        )

        # =====================================================================
        # 6. 🚀 INTERVENTION: Delegate to Child Workflow (e.g. AkshiWorkflow)
        # =====================================================================
        workflow.logger.info(f"🛰️ Delegating intervention to Child Workflow: {request.effective_intervention_workflow}")

        try:
            mission_outcome: TacticalExecutionReport = await workflow.execute_child_workflow(
                request.effective_intervention_workflow,
                arg=request,
                id=f"intervention-{request.session_id}",
                parent_close_policy=workflow.ParentClosePolicy.TERMINATE
            )
        except Exception as e:
            end_if_cancelled(e)
            workflow.logger.error(f"❌ Child Workflow '{request.effective_intervention_workflow}' failed: {str(e)}")
            mission_outcome = {"status": "FAILED", "error": failure_reason(e), "step_reports": []}
        else:
            workflow.logger.info(
                f"✅ [INTERVENTION] Child workflow completed | Status: {getattr(mission_outcome, 'status', mission_outcome.get('status', 'Unknown') if isinstance(mission_outcome, dict) else 'Unknown')}"
            )

        end_if_cancelled()                  # the intervention may have caught its cancellation and reported a failure
        if isinstance(mission_outcome, dict):
            execution_results = mission_outcome.get("step_reports", [])
        else:
            execution_results = getattr(mission_outcome, "step_reports", [])

        # An intervention that stopped early reports only the steps it finished: count the others as not attained
        if workflow.patched("intervention-stopped-v1"):
            stopped = (mission_outcome.get if isinstance(mission_outcome, dict)
                       else lambda key: getattr(mission_outcome, key, None))
            execution_results = with_unfinished_steps(execution_results, _plan_steps(request.macro_plan),
                                                      stopped("status"), stopped("error"))

        # =====================================================================
        # 7. 📖 DEBRIEF: Narrative Synthesis (Avatar: Rama)
        # =====================================================================
        total_steps = len(execution_results)

        def is_attained(res):
            if hasattr(res, 'attained'):
                return res.attained
            if isinstance(res, dict):
                return res.get('attained', False)
            return False

        success_count = sum(1 for r in execution_results if is_attained(r))
        any_step_failed = success_count < total_steps

        # Every step can pass while the objective is still unmet (a read-only plan for a "diagnose and remediate"
        # mission). Scoring that 1.0 marks the incident RESOLVED and lets history replay the same plan forever.
        diagnosed_only = workflow.patched("objective-attainment-v1") and (
            _remediation_not_performed(request)
            or (workflow.patched("objective-attainment-v2") and _diagnosis_only(request)))
        if diagnosed_only:
            workflow.logger.info(
                "🩹 [ATTAINMENT] Objective asks for remediation but nothing could change (dry run or a Read-Only "
                "mission): scoring as partial")
            any_step_failed = True

        formatted_results = []
        for r in execution_results:
            if hasattr(r, "model_dump"):
                formatted_results.append(r.model_dump())
            elif isinstance(r, dict):
                formatted_results.append(r)
            else:
                formatted_results.append({"result": str(r)})

        debrief_brief = SummaryBrief(
            session_id=request.session_id,
            trace_id=request.trace_id,
            template_id=request.template_id,
            agent_name=request.agent_name,
            step_results=formatted_results,
            original_objective=request.sub_objective,
            is_partial_success=any_step_failed,
            total_steps=total_steps,
            success_count=success_count,
            metadata=request.metadata
        )

        logger.debug(f"🎯 [DEBRIEF] Created SummaryBrief: - {debrief_brief.model_dump()}")
        held = await self._enforce_budget(request, "execution")
        if held is not None:
            return held

        final_report: IntelligenceReport = await workflow.execute_activity(
            mapping[ActivityRoles.DEBRIEF],
            args=[debrief_brief.model_dump()],
            **get_activity_options(ActivityRoles.DEBRIEF)
        )

        # =====================================================================
        # 8. 🎓 AAR: Learning Commitment (Avatar: Krishna)
        # =====================================================================
        def get_val(obj, key, default=None):
            if hasattr(obj, key):
                return getattr(obj, key)
            if isinstance(obj, dict):
                return obj.get(key, default)
            return default

        summary_text = get_val(final_report, "narrative_summary", "No summary available.")
        takeaways_list = get_val(final_report, "key_takeaways", [])
        flattened_aha = " | ".join(takeaways_list) if takeaways_list else "Mission completed with standard results."

        execution_data_bundle = []
        for r in execution_results:
            if hasattr(r, "model_dump"):
                execution_data_bundle.append(r.model_dump())
            elif isinstance(r, dict):
                execution_data_bundle.append(r)
            else:
                execution_data_bundle.append({"raw_result": str(r)})

        all_attained = all(
            (r.attained if hasattr(r, 'attained') else r.get('attained', False))
            for r in execution_results
        ) if execution_results else True
        steps_attained = all_attained
        if diagnosed_only:
            all_attained = False

        aar_request = AfterActionReport(
            session_id=request.session_id,
            trace_id=request.trace_id,
            template_id=request.template_id,
            agent_name=request.agent_name,
            mission_id=request.session_id,
            summary_brief=summary_text,
            aha_moment=flattened_aha,
            execution_data=execution_data_bundle,
            success_score=1.0 if all_attained else 0.5,
            metadata=request.metadata
        )
        workflow.logger.info(f"🎓 [AAR] Preparing learning anchor | Success score: {aar_request.success_score}")

        anchor: LearningAnchor = await workflow.execute_activity(
            mapping[ActivityRoles.AAR],
            args=[aar_request.model_dump()],
            **get_activity_options(ActivityRoles.AAR)
        )

        memory_id = "unknown"
        anchor_is_success = False

        if isinstance(anchor, bool):
            anchor_is_success = anchor
            memory_id = request.session_id if anchor else "failed_to_anchor"
            workflow.logger.info(f"🗃️ [AAR] Simple Boolean Anchor received. Status: {anchor_is_success}")
        elif anchor is not None:
            if hasattr(anchor, 'success'):
                anchor_is_success = anchor.success
                memory_id = anchor.memory_id
            elif isinstance(anchor, dict):
                anchor_is_success = anchor.get('success', False)
                memory_id = anchor.get('memory_id', 'unknown')
            workflow.logger.info(f"🗃️ [AAR] Wisdom anchored at: {memory_id} | Status: {anchor_is_success}")

        anchored_wisdom_id = memory_id if anchor_is_success else None

        # =====================================================================
        # 9. 🏁 COMPLETION: The Callback (Avatar: Buddha)
        # =====================================================================
        if all_attained:
            final_status = "COMPLETED"
        elif diagnosed_only and steps_attained:
            final_status = "PARTIAL"
        elif any((r.attained if hasattr(r, 'attained') else r.get('attained', False)) for r in execution_results):
            final_status = "PARTIAL"
        else:
            final_status = "FAILED"

        # Learning edge: derive constraints from this run's verdicts; score the ones it was planned with
        if workflow.patched("learning-edge-v1") and request.template_id:
            try:
                await workflow.execute_activity(
                    "commit_mission_constraints",
                    arg={"tenant_id": (request.metadata or {}).get("tenant_id"), "template_id": request.template_id,
                         "session_id": request.session_id,
                         "plan_steps": [s.model_dump() if hasattr(s, "model_dump") else s
                                        for s in _plan_steps(request.macro_plan)],
                         "step_reports": execution_data_bundle, "used_ids": getattr(self, "_constraint_ids", []),
                         "final_status": final_status},
                    start_to_close_timeout=timedelta(seconds=60),
                    retry_policy=RetryPolicy(maximum_attempts=2),
                )
            except Exception as e:
                end_if_cancelled(e)
                workflow.logger.warning(f"⚠️ [CONSTRAINTS] commit failed: {e}")

        # Lessons: what this run proved about the fault (FOUND diagnosis; an approved change's checked outcome)
        if workflow.patched("learning-lessons-v1") and request.template_id:
            try:
                await workflow.execute_activity(
                    "commit_mission_lessons",
                    arg={"tenant_id": (request.metadata or {}).get("tenant_id"), "template_id": request.template_id,
                         "lineage_key": request.lineage_key, "fingerprint": _fingerprint_of(request.metadata),
                         "session_id": request.session_id, "step_reports": execution_data_bundle},
                    start_to_close_timeout=timedelta(seconds=60),
                    retry_policy=RetryPolicy(maximum_attempts=2),
                )
            except Exception as e:
                end_if_cancelled(e)
                workflow.logger.warning(f"⚠️ [LESSONS] commit failed: {e}")

        try:
            if hasattr(final_report, "model_dump"):
                report_data = final_report.model_dump()
            elif isinstance(final_report, dict):
                report_data = final_report
            else:
                report_data = {"summary": str(final_report)}

            report_data.update({
                "anchored_wisdom_id": anchored_wisdom_id,
                "success_score": getattr(aar_request, 'success_score', 0.95)
            })

            manifest = MissionManifest(
                session_id=request.session_id,
                trace_id=request.trace_id,
                template_id=request.template_id,
                agent_name=request.agent_name,
                # A mission proposed straight to the agent has no mission_request_id (Sutram sets one): without
                # this fallback MissionManifest refused None and the workflow task retried forever (12 Dec)
                mission_id=request.mission_request_id or request.session_id,
                mission_request_id=request.mission_request_id or request.session_id,
                final_report=report_data,
                mission_status=final_status,
                callback_url=request.callback_url,
                metadata=request.metadata,
                # What each step really did, so the orchestrator can mark completed / not performed / failed
                step_reports=execution_data_bundle,
            )
        except Exception as e:
            workflow.logger.error(f"❌ [MANIFEST] Failed to package mission results: {str(e)}")
            raise

        ack: CallbackAck = await workflow.execute_activity(
            mapping[ActivityRoles.COMPLETION],
            arg=manifest,
            **get_activity_options(ActivityRoles.COMPLETION)
        )

        workflow.logger.info(f"📨 [CALLBACK] Sending completion to: {request.callback_url}")

        is_received = ack.orchestrator_received if hasattr(ack, 'orchestrator_received') else (
            ack.get('orchestrator_received', False) if isinstance(ack, dict) else False)
        is_success = ack.success if hasattr(ack, 'success') else (
            ack.get('success', False) if isinstance(ack, dict) else False)
        token = ack.next_mission_token if hasattr(ack, 'next_mission_token') else (
            ack.get('next_mission_token') if isinstance(ack, dict) else None)

        continuation_token = token if is_success else None

        if not is_received:
            error_msg = ack.error_message if hasattr(ack, 'error_message') else (
                ack.get('error_message', 'Unknown Error') if isinstance(ack, dict) else 'Unknown Error')
            workflow.logger.error(f"❌ [COMPLETION] Sutram failed to acknowledge: {error_msg}")
        else:
            workflow.logger.info(
                f"✅ [COMPLETION] Sutram acknowledged | Has continuation token: {continuation_token is not None}")

        report_text = get_val(final_report, "narrative_summary", "Mission summary processed.")
        workflow.logger.info(
            f"🏁 [MISSION END] Session: {request.session_id} | Status: {final_status} | Wisdom anchored: {anchored_wisdom_id is not None}")

        return {
            "status": final_status,
            "mission_id": request.session_id,
            "category": self.active_category,
            "profile": self.active_profile,
            "anchored_wisdom_id": anchored_wisdom_id,
            "next_steps_token": continuation_token,
            "debug_mode": debug_mode,
            "report": report_text
        }

    # =====================================================================
    # 🛠️ GATE INTERVENTION DISPATCHER & HELPER METHODS
    # =====================================================================

    async def _execute_intervention_child_workflow(
            self,
            request: MissionRequest,
            agent_name: str,
            step_id: str,
            action_name: str,
            action_input: Dict[str, Any],
            reflection: str,
            task_queue: str,
            workflow_id_suffix: str = ""
    ):
        """Reusable helper to build MacroPlan and dispatch child intervention workflows."""
        callback = settings.endpoints.get("SUTRAM_CALLBACK_URL")
        session_id = request.session_id
        template_id = request.template_id

        steps = [
            {
                "step_id": step_id,
                "step_name": agent_name.split("-")[0],
                "action_name": action_name,
                "action_input": action_input,
                "intervention_workflow_name": "",
                "dependencies": [],
                "status": "pending",
                "is_dry_run": False
            }
        ]

        macro_plan_obj = MacroPlan(
            steps=steps,
            reflection=reflection,
            confidence_score=1.0
        )

        prefix = agent_name.replace("-service", "").capitalize()
        child_session_id = f"{session_id}--{prefix}-{uuid.uuid4().hex[:4]}"

        mission_payload = MissionRequest(
            session_id=child_session_id,
            trace_id=child_session_id,
            agent_name=agent_name,
            template_id=template_id,
            sub_objective=request.sub_objective,
            macro_plan=macro_plan_obj,
            callback_url=callback,
            metadata={"tenant_id": self.tenant_id}
        )

        workflow_name = f"{agent_name}_InterventionWorkflow"
        target_workflow_id = f"{child_session_id}{workflow_id_suffix}"

        workflow.logger.info(
            f"🚀 Spawning Child Workflow '{workflow_name}' [ID: {target_workflow_id}] on queue '{task_queue}'")

        return await workflow.execute_child_workflow(
            workflow_name,
            arg=mission_payload,
            id=target_workflow_id,
            task_queue=task_queue
        )

    async def _handle_salary_gate(self, request: MissionRequest):
        """Handles SALARY gate initialization and clarification dispatch."""
        workflow.logger.info(f"[SDK WORKFLOW RUN] Processing SALARY gate logic for session: {request.session_id}")

        stream_payload = {
            "session_id": request.session_id,
            "tenant_id": self.tenant_id,
            "message": "Initiating salary details verification. Please provide your basic salary, HRA, and deduction proofs.",
            "auth_token": request.metadata.get("auth_token") or request.metadata.get("token", ""),
            "mission_context": {
                "active_gate": "SALARY",
                "template_id": request.template_id,
                "agent_name": request.agent_name,
                "objective": request.sub_objective,
                "sub_objective": request.sub_objective
            }
        }

        task_queue = settings.credentials.get("CLARIFICATION_AGENT_TASK_QUEUE")
        # 1. Trigger Clarification Child Workflow
        await self._execute_intervention_child_workflow(
            request=request,
            agent_name="clarification-service",
            step_id="clarification-01",
            action_name="seed_salary_questionnaire_ledger",
            action_input=stream_payload,
            reflection="Executing clarification validation",
            task_queue=task_queue
        )


    async def _handle_consent_gate(self, request: MissionRequest, source_gate: str = "CONSENT"):
        """Handles CONSENT gate initialization and compliance ticket creation."""
        workflow.logger.info(f"[SDK WORKFLOW RUN] Processing CONSENT gate logic (Source: {source_gate})")

        env_val = os.environ.get("Gateway_Auto_Approved", "false").lower()
        is_auto_approved = env_val in ("true", "1", "yes")
        consent_status = "APPROVED" if is_auto_approved else "PENDING"
        user_id = request.metadata.get("user_id", "default_user")

        updated_consent_payload = {
            "session_id": request.session_id,
            "tenant_id": (request.metadata.get("tenant_id") or self.tenant_id),
            "template_id": request.template_id,
            "user_id": user_id,
            "target_entity": "hard_coded_file.txt",
            "target_location": "hard_coded_file_location",
            "target_approver": user_id,
            "target_type": "File",
            "status": consent_status,
            "purpose": [self.active_category],
        }

        consent_provision_input = {
            "tenant_id": (request.metadata.get("tenant_id") or self.tenant_id),
            "consent_data": updated_consent_payload
        }

        task_queue = settings.credentials.get("CONSENT_AGENT_TASK_QUEUE")

        await self._execute_intervention_child_workflow(
            request=request,
            agent_name="consent-management-service",
            step_id="consent-01",
            action_name="instantiate_compliance_ticket_node",
            action_input=consent_provision_input,
            reflection="Executing consent validation",
            task_queue=task_queue,
            workflow_id_suffix="-consent-01"
        )
        workflow.logger.info("💤 [HIBERNATION SET] Consent utility phase COMPLETED")

    # =====================================================================
    # 🛠️ SEQUENTIAL GATE DISPATCHER
    # =====================================================================

    async def _handle_gate_for_stream(self, request: MissionRequest, gate_item: Dict[str, Any]):
        """Dispatches an approval card for a specific actor and gate in order."""
        gate_name = gate_item.get("gateway", "PROPOSAL")
        actor_name = gate_item.get("actor", "tenantadmin.testing3@yantramops.com")
        status = gate_item.get("status", "PENDING")
        task_queue = settings.credentials.get("CLARIFICATION_AGENT_TASK_QUEUE")

        sutram_source_state = request.metadata.get("sutram_source_state","")

        workflow.logger.info(f"📡 [GATE STREAMING] Streaming {gate_name} approval card for Actor: {actor_name} \n"
                             f"TASK QUEUE : {task_queue} \n"
                             f"Mission Request Id: {request.mission_request_id} \n"
                             f"Sutram source node: {sutram_source_state} \n"
                             f"Session Id: {request.session_id} \n")

        sutram_base_url = settings.endpoints.get("SUTRAM_BASE_URL", "http://127.0.0.1:7002")

        if request.sutram_base_url:
            sutram_base_url = request.sutram_base_url

        stream_payload = {
            "session_id": request.session_id,
            "mission_request_id": request.mission_request_id,
            "sutram_source_state": sutram_source_state,
            "sutram_base_url": sutram_base_url,
            "tenant_id": self.tenant_id,
            "gate": gate_name,
            "actor": actor_name,
            "status": status,
            "message": f"Please approve {gate_name} gate for processing further.",
            "auth_token": request.metadata.get("auth_token") or request.metadata.get("token", ""),
            "mission_context": {
                "active_gate": gate_name,
                "target_actor": actor_name,
                "template_id": request.template_id,
                "agent_name": request.agent_name,
                "objective": request.sub_objective,
                "sub_objective": request.sub_objective
            }
        }

        await self._execute_intervention_child_workflow(
            request=request,
            agent_name="clarification-service",
            step_id=f"clarification_{gate_name}_{actor_name.split('@')[0]}_01",
            action_name="seed_gate_approval_card",
            action_input=stream_payload,
            reflection=f"Executing gate approval stream for {gate_name}",
            task_queue=task_queue
        )

    # Depricating as all workflow updates should be driven
    async def _stream_gate_status_notification(
            self,
            request: MissionRequest,
            gate_name: str,
            status: str,
            actor_name: str = None,
            custom_message: str = None
    ):
        """
        Dispatches a dynamic status update card (APPROVED / REJECTED)
        back to Sutram stream for user notification.
        """
        status_upper = str(status or "PENDING").upper()
        gate_upper = str(gate_name or "PROPOSAL").upper()

        # 🟢 SAFE ACTOR EXTRACTION (Fixes TypeError: argument of type 'NoneType' is not iterable)
        safe_actor = str(actor_name or "tenantadmin.testing3@yantramops.com")
        actor_slug = safe_actor.split('@')[0].lower() if '@' in safe_actor else safe_actor.lower()
        sutram_source_state = request.metadata.get("sutram_source_state","")

        workflow.logger.info(
            f"📡 [GATE STATUS STREAM] Streaming {gate_upper} ({status_upper}) update card for Actor: {safe_actor}\n"
            f"Mission Request Id: {request.mission_request_id} \n"
            f"Sutram source state: {sutram_source_state} \n"
        )

        sutram_base_url = settings.endpoints.get("SUTRAM_BASE_URL", "http://127.0.0.1:7002")

        if request.sutram_base_url:
            sutram_base_url = request.sutram_base_url


        stream_payload = {
            "session_id": request.session_id,
            "mission_request_id": request.mission_request_id,
            "sutram_source_state": sutram_source_state,
            "sutram_base_url": sutram_base_url,
            "tenant_id": self.tenant_id,
            "gate": gate_upper,
            "status": status_upper,
            "actor": safe_actor,
            "message": custom_message or f"Gate {gate_upper} status updated to {status_upper} by {safe_actor}.",
            "auth_token": request.metadata.get("auth_token") or request.metadata.get("token", ""),
            "mission_context": {
                "active_gate": gate_upper,
                "target_actor": safe_actor,
                "template_id": request.template_id,
                "agent_name": request.agent_name,
                "objective": request.sub_objective,
                "sub_objective": request.sub_objective
            }
        }



        #task_queue = settings.credentials.get("CLARIFICATION_AGENT_TASK_QUEUE")

        # # 🟢 DETERMINISTIC WORKFLOW SUFFIX (Fixes Temporal Nondeterminism error)
        # await self._execute_intervention_child_workflow(
        #     request=request,
        #     agent_name="clarification-service",
        #     step_id=f"clarification_status_{gate_upper.lower()}_{actor_slug}_01",
        #     action_name="stream_gate_update_card",
        #     action_input=stream_payload,
        #     reflection=f"Streaming gate status update for {gate_upper} ({status_upper})",
        #     task_queue=task_queue,
        #     workflow_id_suffix=f"-status-{gate_upper.lower()}-{actor_slug}"
        # )

    async def _dispatch_gate_interventions(self, request: MissionRequest, blocked_gate_items: List[Any]):
        """
        Sequentially iterates over blocked gates in strict definition order
        and streams them to Sutram, skipping any items that are already APPROVED or COMPLETED.
        """
        workflow.logger.info(f"🛡️ [GATE DISPATCHER] Gate will be handeled through UI Only : {blocked_gate_items}")
        workflow.logger.info(f"🛡️ [GATE DISPATCHER] REturning from here ")
        return

        # Normalize incoming list items into uniform dictionaries
        normalized_items: List[Dict[str, Any]] = []
        for item in blocked_gate_items:
            if isinstance(item, dict):
                normalized_items.append(item)
            elif isinstance(item, str):
                normalized_items.append({
                    "gateway": item,
                    "actor": "tenantadmin.testing3@yantramops.com",
                    "status": "PENDING"
                })

        # Filter out gates that are already APPROVED or COMPLETED (case-insensitive)
        active_blocked_items = [
            item for item in normalized_items
            if str(item.get("status", "")).strip().upper() not in ("APPROVED", "COMPLETED")
        ]

        # Extract distinct active blocked gate names for logging or tracking
        blocked_gate_names = [item["gateway"] for item in active_blocked_items]

        # 3. Sequentially stream approval cards for each remaining blocked gate item
        for gate_item in active_blocked_items:
            gate_name = gate_item["gateway"]
            actor = gate_item.get("actor", "N/A")

            if gate_name == "SALARY":
                await self._handle_salary_gate(request)
            elif gate_name == "CONSENT":
                await self._handle_consent_gate(request)
                await self._handle_gate_for_stream(request, gate_item)
            else:
                logger.info(
                    f"⏩ [GATE DISPATCH] Streaming gate card: {gate_name} (Actor: {actor})"
                )
                await self._handle_gate_for_stream(request, gate_item)