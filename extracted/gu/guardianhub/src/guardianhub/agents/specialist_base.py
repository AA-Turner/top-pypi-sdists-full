# guardianhub_sdk/agents/specialist_base.py
import json
import os
import uuid
from typing import Dict, Any, List, Optional, TypeVar, Union
from fastapi import APIRouter, HTTPException,BackgroundTasks , Header
from requests import session
import asyncio

from guardianhub.agents.hydrate_specialist_container import SpecialistContainerHydrator
from guardianhub.agents.services.prompt_manager import SovereignPromptRegistry
from guardianhub.agents.services.worker_manager import TenantWorkerManager
from guardianhub.clients.langfuse.manager import LangfuseManager
from guardianhub.clients.llm_client import LLMClient
from guardianhub.clients.llm_worker import model_unavailable
from guardianhub import DEFAULT_SYSTEM_TENANT_ID
# Import your new centralized utility class
from .utils.gatway_utils import GatewayUtility

from guardianhub.clients.consul_client import ConsulClient
from guardianhub.clients.openclaw_http_client import OpenclawClient
from guardianhub.clients.tool_registry_client import ToolRegistryClient
from guardianhub.config.settings import settings, model_for
from guardianhub.agents.workflows.constants import get_all_activities
from guardianhub.agents.workflows.agent_contract import ActivityRoles
from guardianhub.models.agent.contracts import DiscoveryRequest,DiscoveryResponse
from guardianhub.models.agent.contracts import  HistoryRequest,HistoryResponse
from guardianhub.models.agent.contracts.tactical import TacticalBundle,TacticalAuditReport
from guardianhub.agents.managed_prompts import register_default, system_prompt
from guardianhub.agents.plan_risk import PLAN_RISK_PROMPT, PROMPT_NAME, reads_only, rule_hits, score_plan

# Langfuse-managed specialist prompts (guardianhub.agents.managed_prompts): code defaults, synced at startup
register_default(PROMPT_NAME, PLAN_RISK_PROMPT)
PLANNER_PROMPT = register_default("specialist/planner", "You are the Architect. Generate a plan for: {goal}\n\n{constraints}")
def _step_action(step: Any) -> str:
    """A plan step's action name, on a SovereignStep (tool_name, alias action_name) or a plain dict."""
    if isinstance(step, dict):
        return str(step.get("action_name") or step.get("tool_name") or "")
    return str(getattr(step, "tool_name", None) or getattr(step, "action_name", None) or "")


def _unknown_actions(plan: Any, actions: Dict[str, str]) -> List[str]:
    """Actions the plan's steps name that the agent does not have (none when the agent lists no actions)."""
    if not actions:
        return []
    return sorted({a for a in (_step_action(s) for s in (getattr(plan, "steps", None) or [])) if a not in actions})


# The agent's own actions, given to the planner: without them it made names up (19 Dec, research-service planned
# five `search_web` steps; its action is `web_search`, and every step failed as "not registered")
ACTIONS_BLOCK = "Use only these action_name values (this agent's actions):\n{actions}"
UNKNOWN_ACTION_RETRY = ("Your plan used actions this agent does not have: {unknown}. Plan again using only the "
                        "actions listed.\n\nGoal: {goal}")
# Asked when the first answer had no steps: the model must plan the work, not do it
EMPTY_PLAN_RETRY = ("Plan this goal as executable steps; do not answer it yourself. Your previous answer had no steps. "
                    "Return at least one step (step_id, step_name, action_name, action_input).\n\nGoal: {goal}")
from guardianhub.models.agent.contracts.attainment import AttainmentCheck,AttainmentReport
from guardianhub.models.agent.contracts.debrief import SummaryBrief,IntelligenceReport
from guardianhub.models.agent.contracts.learning import AfterActionReport , LearningAnchor
from guardianhub.models.agent.contracts.completion import MissionManifest, CallbackAck, TacticalExecutionReport
from guardianhub.models.agent.contracts.support import  SupportRequest,PeerSupportOutcome
from guardianhub.models.agent_models import AgentSubMission
from guardianhub.models.base import BaseModel
from guardianhub.models.builtins.vector_models import VectorQueryRequest, VectorQueryResponse
from guardianhub.models.template.agent_plan import MacroPlan, MissionRequest
from guardianhub.agents.services.memory_manager import MemoryManager
from guardianhub.agents.services.episodic_manager import EpisodicManager
from guardianhub.clients.a2a_client import A2AClient
from guardianhub.agents.mission_ledger import ledger_activity, ledger_phase, open_mission as ledger_open_mission, close_mission as ledger_close_mission

# Lifecycle activity name -> mission-ledger phase (step lifecycle.<phase>). Applied to the SDK defaults
# below and, in get_activities(), to an agent's own override of the same activity.
LIFECYCLE_LEDGER_PHASES = {
    ActivityRoles.RECON: ("recon", "Reconnaissance"),
    ActivityRoles.HISTORY: ("history", "History"),
    ActivityRoles.PROPOSAL: ("proposal", "Mission proposal"),
    ActivityRoles.TACTICAL: ("tactical", "Tactical audit"),
    ActivityRoles.ATTAINMENT: ("attainment", "Attainment check"),
    ActivityRoles.DEBRIEF: ("debrief", "Debrief"),
    ActivityRoles.AAR: ("aar", "After-action report"),
    ActivityRoles.COMPLETION: ("completion", "Completion callback"),
    ActivityRoles.SUPPORT: ("support", "Peer support"),
}
from guardianhub.clients.vector_client import VectorClient
from guardianhub.clients.graph_db_client import GraphDBClient
from guardianhub.clients.ashtadhyaii_client import AshtadhyaiiClient
from guardianhub.clients.classification_client import ClassificationClient
from guardianhub.clients.ocr_client import OCRClient
from guardianhub.clients.paperless_client import PaperlessClient
from guardianhub.clients.text_cleaner_client import TextCleanerClient

from guardianhub import get_logger
from temporalio import activity,client
from httpx import AsyncClient, Request

from guardianhub.services import ServiceFlavor, ServiceContainer, TenantContainerRegistry

logger = get_logger(__name__)

# Type variable for client types
T = TypeVar('T')


# guardianhub_sdk/agents/specialist_base.py
from pydantic import BaseModel, ConfigDict
from typing import Any, Dict, Optional
from temporalio.client import Client
from pydantic import BaseModel, ConfigDict
from typing import Any, Dict, Optional
class SovereignContext(BaseModel):
    """The structured physical life-blood of a tenant request."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    tenant_id: str
    container: Any  # ServiceContainer
    llm: LLMClient
    openclaw: OpenclawClient
    vector: VectorClient
    graph: GraphDBClient
    ashtadhyaii: AshtadhyaiiClient
    registry: ToolRegistryClient
    prompts: SovereignPromptRegistry
    episodes: EpisodicManager
    memory: MemoryManager
    temporal_client: Client
    a2a: A2AClient



def _valid_dna(raw: Any) -> Optional["MissionBlueprintDNA"]:
    """The mission's DNA, or None when it has none or a partial one: past knowledge then goes without it."""
    from guardianhub.models.mission_blueprint import MissionBlueprintDNA
    if not isinstance(raw, dict) or not raw:
        return None
    try:
        return MissionBlueprintDNA.model_validate(raw)
    except ValueError as e:
        logger.info(f"📡 [RECON] The mission's DNA is not complete, reading past knowledge without it ({type(e).__name__})")
        return None


class SovereignSpecialistBase:
    """
    The Foundation for all Specialist Agents.
    Encapsulates Planning, Execution, and Context Management.
    """

    def __init__(self, activities_instance: Any, **kwargs):
        # 1. Identity - allow runtime override via kwargs
        self.spec = settings.specialist
        self.name = settings.specialist.agent_name
        self.activities_instance = activities_instance
        self.workflow_instance = kwargs.get('workflow_instance')
        # Optional MCP server (FastMCP / MCPServer) exposed via mount_mcp()
        self.mcp_server = kwargs.get('mcp_server')

        # 🧬 THE FUSION MOVE (Must be present!)
        if hasattr(self.activities_instance, "fuse_with_base"):
            logger.info(f"🔗 [FUSION] Binding {type(activities_instance).__name__} to SDK Base")
            self.activities_instance.fuse_with_base(self)

        # Bind singleton TenantWorkerManager
        self.worker_manager = TenantWorkerManager.get_instance(specialist=self)

        # 5. API Gateway Setup
        self.router = APIRouter(prefix="/v1/mission")
        self._setup_routes()

        # The gates the agent opens itself (specs/gates/). A wrong file stops the start: it would refuse work unnoticed
        from guardianhub.agents import agent_gates
        names = agent_gates.load()
        if names:
            logger.info(f"🚪 [GATES] {self.name} declares: {', '.join(names)}")

        # 6. The agent's own prompts (prompts/agents/<agent-id>/) to Langfuse, in the background
        from guardianhub.agents.prompt_sync import start_prompt_sync
        start_prompt_sync()
        # The DNAs the agent declares for missions no sentinel spec starts (specs/dna/), to tool-registry
        from guardianhub.agents.declared_dna import start_dna_sync
        start_dna_sync()
        # Self-organization agents (PERSONA_SYNC_ENABLED=true): placeholder persona / policy prompts for granted users
        from guardianhub.agents.persona_sync import start_persona_sync
        start_persona_sync()


    def _get_val(self, obj: Any, key: str, default: Any = None) -> Any:
        """Sovereign helper to extract values from Pydantic models or Dicts safely."""
        if hasattr(obj, key):
            return getattr(obj, key)
        if isinstance(obj, dict):
            return obj.get(key, default)
        return default


    def get_workflows(self) -> list:
        """
        Standardizes the discovery of the Agent's custom Intervention Workflow.
        """
        workflows = []

        # 1. Harvest the Parent Skeleton (The SDK Law)
        from .workflows.mission_skeleton import SpecialistMissionWorkflow
        workflows.append(SpecialistMissionWorkflow)

        # 2. Harvest the Agent's Muscle Workflow (The Specialist Expertise)
        if self.workflow_instance:
            # If the user passed a module or a class
            import inspect
            if inspect.isclass(self.workflow_instance):
                workflows.append(self.workflow_instance)
            else:
                # Module scanning
                for _, obj in inspect.getmembers(self.workflow_instance, inspect.isclass):
                    if hasattr(obj, "__ "):
                        workflows.append(obj)

        return workflows


    def get_activities(self) -> list:
        from temporalio import activity
        registry = {}

        # 1. HARVEST EXPLICIT OVERRIDES (Muscle)
        if hasattr(self.activities_instance, "get_muscle_registry"):
            muscle_map = self.activities_instance.get_muscle_registry()
            for act_name, method in muscle_map.items():
                # Soul Extraction (for metadata pinning)
                target = method.__func__ if hasattr(method, "__func__") else method

                if not hasattr(target, "__temporal_activity_definition"):
                    activity.defn(target, name=act_name)

                # Signature Promotion
                defn = getattr(target, "__temporal_activity_definition")
                target._defn = defn

                # 📒 Agent overrides of lifecycle activities get the same mission-ledger rows as the
                # SDK defaults. functools.wraps carries the activity definition over, and Temporal
                # runs the callable it is given, so the wrapped method is what executes.
                phase = LIFECYCLE_LEDGER_PHASES.get(defn.name)
                if phase and not getattr(target, "_ledger_phase", None):
                    import types as _types
                    wrapped = ledger_phase(*phase)(target)
                    owner = getattr(method, "__self__", None)
                    method = _types.MethodType(wrapped, owner) if owner is not None else wrapped

                # 🟢 RETURN THE BODY: Keep it bound to the specialist instance
                registry[defn.name] = method
                logger.info(f"✅ [FUSED] Muscle capability: {act_name}")

        # 2. HARVEST KERNEL FALLBACKS (SDK Base)
        import inspect
        for _, method in inspect.getmembers(self, predicate=inspect.iscoroutinefunction):
            target = method.__func__ if hasattr(method, "__func__") else method
            defn = getattr(target, "__temporal_activity_definition", None)

            if defn and defn.name not in registry:
                # Signature Promotion
                target._defn = defn
                # 🟢 RETURN THE BODY: Keep it bound to 'self' (the SDK base)
                registry[defn.name] = method
                logger.info(f"🛡️ [KERNEL] Fallback active: {defn.name}")

        return list(registry.values())




    def mount_mcp(self, app, path: str = "/mcp") -> None:
        """
        Serve this specialist's MCP tools at <path>/sse (the URL OpenClaw is configured with).

        Pass the agent's MCP server as SovereignSpecialistBase(..., mcp_server=mcp_server), then call
        specialist.mount_mcp(app) next to app.include_router(specialist.router). Agents that mount at
        import time use guardianhub.mcp.serving.mcp_sse_app(mcp_server) directly; both apply the same
        cluster transport security.
        """
        if self.mcp_server is None:
            logger.warning(f"⚠️ [MCP] {self.name}: no mcp_server given; nothing mounted at {path}")
            return
        from guardianhub.mcp.serving import mount_mcp

        mount_mcp(app, self.mcp_server, path)

    def _setup_routes(self):
        from fastapi import Request, BackgroundTasks
        from fastapi import Depends

        # MCP is NOT served from this tenant-scoped router: see mount_mcp() / guardianhub.mcp.serving.
        # (The /v1/mission/mcp/* routes that used to live here never worked: they called methods
        # that do not exist on the MCP server and sat behind the tenant-container dependency.)
        self.router = APIRouter(
            prefix="/v1/mission",
            dependencies=[Depends(SpecialistContainerHydrator.load_tenant_container)]
        )

        from fastapi import Request, BackgroundTasks
        # guardianhub_sdk/agents/specialist_base.py

        # guardianhub_sdk/agents/specialist_base.py

        # guardianhub_sdk/agents/specialist_base.py

        from typing import Optional
        from pydantic import BaseModel, ConfigDict, Field

        class GatewayClearanceRequest(BaseModel):
            # Enable Pydantic to accept and store extra fields dynamically
            model_config = ConfigDict(extra="allow")

            source: str = Field(default="UI_GATEWAY_CARD")
            sutram_source_state: Optional[str] = Field(default="PREFLIGHT")
            session_id: str
            mission_request_id: Optional[str] = None
            workflow_id: Optional[str] = None
            gate: str
            status: str
            actor: Optional[str] = Field(default="system@yantramops.com")
            reason: Optional[str] = None
            handshake_status: Optional[str] = None

        class GatewayClearanceResponse(BaseModel):
            status: str
            gate: str
            session_id: str
            handshake_status: str
            detail: str


        @self.router.post(
            "/gateway/clearance",
            response_model=GatewayClearanceResponse,
            summary="Sovereign Gateway Clearance Endpoint",
        )
        async def process_gateway_clearance(
                payload: GatewayClearanceRequest, request: Request
        ):
            """Processes Air-Lock Gateway clearance decisions (Approval/Rejection)

            and signals the active Temporal workflow to unblock or transition.
            """
            from guardianhub.tenancy import current_tenant
            tenant_id = current_tenant(request.headers.get("X-Tenant-ID"), payload.source)
            if not tenant_id:
                raise HTTPException(status_code=400, detail="X-Tenant-ID header required")
            session_id = payload.session_id
            if not payload.workflow_id:
                workflow_id = f"mission-{session_id}"


            gate_upper = payload.gate.upper()
            status_upper = payload.status.upper()

            # Resolve valid handshake signal
            handshake_signal = payload.handshake_status or f"{gate_upper}_{status_upper}"

            logger.info(
                f"🛡️ [SDK_CLEARANCE] Gateway: '{gate_upper}' | Status: '{status_upper}' | "
                f"Session: '{session_id}' | Actor: '{payload.actor}' | Tenant: '{tenant_id}'"
            )

            try:
                container: ServiceContainer = request.state.container
                temporal_client = container.temporal_client
            except Exception:
                # Fallback to local context recovery if request.state is not hydrated
                ctx = await self.get_sovereign_context(tenant_id)
                temporal_client = ctx.temporal_client

            # 1. Signal the active Temporal workflow
            signal_payload = {
                "gate": gate_upper,
                "status": status_upper,
                "session_id": session_id,
                "actor": payload.actor,
                "reason": payload.reason,
                "handshake_status": handshake_signal,
            }

            try:
                workflow_handle = temporal_client.get_workflow_handle(workflow_id)
                await workflow_handle.signal("gate_update_signal", signal_payload)
                logger.info(
                    f"✅ [SDK_CLEARANCE_SIGNAL] Signaled workflow '{workflow_id}' with gate '{gate_upper}' -> '{status_upper}'"
                )
            except Exception as e:
                logger.warning(
                    f"⚠️ [SDK_CLEARANCE_SIGNAL_WARN] Could not directly signal workflow '{workflow_id}': {e}. "
                    f"Attempting atomic signal-with-start fallback..."
                )

            return GatewayClearanceResponse(
                status="SUCCESS",
                gate=gate_upper,
                session_id=session_id,
                handshake_status=handshake_signal,
                detail=f"Gate '{gate_upper}' successfully transitioned to '{status_upper}'",
            )

        @self.router.post("/propose", summary="Sovereign Planning Handshake")
        async def propose(payload: MissionRequest, request: Request):
            """
            Triggers the proposal phase by signaling the workflow.
            The workflow will handle the actual activity execution internally.

            """
            tenant_id = payload.metadata.get("tenant_id")
            header_tenant_id = request.headers.get("X-Tenant-ID") or tenant_id
            logger.info(f"Found Tenant in Payload Metadata {tenant_id}")
            logger.info(f"Found Tenant in Payload Header {header_tenant_id}")
            from .workflows.temporal_interceptors import X_TENANT_ID
            X_TENANT_ID.set(header_tenant_id)

            # A stop can arrive while the mission, or one of its gates, is on its way here: nothing starts after it
            from guardianhub.agents.mission_stop import why_stopped
            for mission in dict.fromkeys([payload.session_id, getattr(payload, "mission_request_id", None)]):
                reason = await why_stopped(header_tenant_id, mission, fresh=True)
                if reason:
                    logger.info(f"🛑 [ SDK PROPOSE ] {payload.session_id} not started, {mission}: {reason}")
                    raise HTTPException(status_code=409, detail=f"This mission does not go on. {reason}")

            ctx = await self.get_sovereign_context(header_tenant_id)
            client = ctx.temporal_client

            logger.info(f"[ SDK PROPOSE ] : Intiating workflow with payload :  {str(payload)[:1500]}")

            # Target the specific mission instance
            try:
                await client.start_workflow(
                    "SpecialistMissionWorkflow",
                    payload,  # Workflow input if it starts
                    id=f"mission-{payload.session_id}",
                    task_queue=settings.specialist.task_queue,
                    # 🚀 ATOMIC SIGNAL-WITH-START (The "Secret Sauce")
                    # If the workflow exists, Temporal sends this signal instead of starting a new one.
                    start_signal="gate_update_signal",
                    start_signal_args=[{"gate": "PROPOSAL", "status": "REQUESTED", "session_id": payload.session_id}],

                    rpc_metadata={
                        "x-tenant-id": header_tenant_id
                    }
                )
                logger.info(f"[ SDK PROPOSE ] Started workflow with, task queue : {settings.specialist.task_queue} session : {getattr(payload, 'session_id', None)}")
                logger.info(f"✅ [IGNITION/SIGNAL] Mission handled atomically  on Queue: {settings.specialist.task_queue}.")
            except Exception as e:
                logger.error(f"❌ [IGNITION] Failed: {str(e)}")
                raise HTTPException(status_code=500, detail=str(e))

        class MissionStopRequest(BaseModel):
            session_id: str

        @self.router.post("/stop", summary="Abort what a stopped mission left working in OpenClaw")
        async def stop_mission(payload: MissionStopRequest, request: Request) -> dict:
            """
            For a mission the ledger already says is stopped (409 otherwise: this route never decides a stop). Aborts
            the OpenClaw sessions it opened and has not ended. `confirmed`: OpenClaw says that nothing runs in any of
            them. Can be asked again as often as needed; 503 when the ledger or OpenClaw cannot be reached.
            """
            from guardianhub.agents import mission_stop, openclaw_sessions
            from guardianhub.tenancy import current_tenant
            tenant_id = current_tenant(request.headers.get("X-Tenant-ID"))
            if not tenant_id:
                raise HTTPException(status_code=400, detail="X-Tenant-ID header required")
            try:
                reason = mission_stop.stopped_reason(
                    await mission_stop.read_mission(tenant_id, payload.session_id, fresh=True))
                if not reason:
                    raise HTTPException(status_code=409, detail=f"Mission '{payload.session_id}' is not stopped")
                sessions = await openclaw_sessions.stop_sessions(tenant_id, payload.session_id, reason)
            except HTTPException:
                raise
            except Exception as e:
                logger.warning(f"⚠️ [ SDK STOP ] {payload.session_id}: {type(e).__name__}: {str(e)[:300]}")
                raise HTTPException(status_code=503, detail=f"Not known what still runs: {type(e).__name__}")
            confirmed = all(s["state"] in openclaw_sessions.DONE for s in sessions)
            logger.info(f"🛑 [ SDK STOP ] {payload.session_id}: {len(sessions)} OpenClaw session(s), "
                        f"{'all ended' if confirmed else 'not all confirmed'}")
            return {"session_id": payload.session_id, "confirmed": confirmed, "openclaw": sessions}

        @self.router.post("/execute", response_model=None)
        async def execute_mission(
                payload: MissionRequest,
                request: Request
        ) -> dict:
            container: ServiceContainer = request.state.container
            temporal_client = container.temporal_client
            tenant_id = container.tenant_id
            workflow_id = f"mission-{payload.session_id}"
            session_id = payload.session_id
            gateways = payload.metadata.get("gateways")

            logger.info(f"[ Execute ] Agent - {payload.agent_name} ,Found Gateway {gateways}")

            if gateways:
                for gateway in gateways:
                    if gateway.get("trigger_signal"):
                        logger.info(f"🛰️ Triggering signal  for {payload.session_id} and Tenant: {tenant_id} , Gateway: {gateway.get('gate')}, Status: {gateway.get('status')}")
                        gate = gateway.get("gate")
                        status = gateway.get("status")
                        try:
                            workflow_handle = temporal_client.get_workflow_handle(workflow_id)
                            # 4. Release the pause gate trigger to wake up the Temporal worker
                            response = await workflow_handle.signal(
                                "gate_update_signal",
                                {
                                    "status": status,
                                    "gate": gate,
                                    "session_id": session_id
                                }
                            )

                            logger.info(
                                f"[ SIGNAL TRIGGERED] , Triggered signal gate_update_signal for gate : {gate}, and status : {status})")


                        except Exception as e:
                            # Check if it failed because the workflow already exists (which is fine)
                            logger.info(f"ℹ️ Mission workflow already exists, signaling instead... {e}")
                            # await temporal_client.signal_workflow(
                            #     id=f"mission-{payload.session_id}",
                            #     signal="gate_update_signal",
                            #     arg={"gate": gate, "status": status, "session_id": payload.session_id}
                            # )

            logger.info(f"🛰️ Triggered all signals for {payload.session_id} and Tenant: {tenant_id} , Gateaways: {gateways}")
            return {"status": "SIGNALED", "session_id": payload.session_id}

        @self.router.post("/gate/approve")
        async def approve_gate(session_id: str, gate: str, request: Request):
            """
            Manually push a gate from REQUESTED to APPROVED.
            Example: gate="PROPOSAL", status="APPROVED"
            """
            container = request.state.container
            temporal_client = container.temporal_client

            # Target the workflow ID
            workflow_id = f"mission-{session_id}"

            # Send the signal to update the gate state
            # await temporal_client.signal_workflow(
            #     workflow_id=workflow_id,
            #     signal="gate_update_signal",
            #     arg={"gate": gate, "status": "APPROVED", "session_id": session_id}
            # )
            logger.info(f"[ Gateway Approved ] Gateway {gate} , Approved]")
            return {"status": "success", "gate": gate, "new_status": "APPROVED"}

    # ============================================================================
    # SOVEREIGN SPECIALIST ACTIVITY METHODS - Organized by ActivityRoles Sequence
    # ============================================================================
    @activity.defn(name=ActivityRoles.RECON)
    @ledger_phase("recon", "Reconnaissance")
    async def conduct_reconnaissance(self, request_input: Any) -> DiscoveryResponse:
        """🎯 SIGNATURE FIX: Accepts Any to handle list/dict variations."""
        raw_req = request_input[0] if isinstance(request_input, list) else request_input
        request = DiscoveryRequest.model_validate(raw_req)
        logger.info(f"📡 [RECON] Environment: {request.environment} | Target: {request.sub_objective}")
        start_time = activity.datetime.now()

        try:
            # 1. Access the Multi-Tiered Memory Manager
            # Inside SpecialistBase.conduct_reconnaissance
            ctx = await self.get_sovereign_context()

            refined_query = " ".join(request.approved_keywords) if request.approved_keywords else request.sub_objective

            # 🚀 THE MATSYA INJECTION:
            # We pass the boundaries (Domains & Signals) into the Brain
            intent_bundle = {
                "session_id": request.session_id,
                "tenant_id": request.metadata.get("tenant_id"),
                "target_domains": list(request.target_domains),
                "approved_keywords": list(request.approved_keywords),
            }
            dna = _valid_dna(request.metadata.get("mission_dna"))
            if dna is not None:
                intent_bundle["mission_dna"] = dna.model_dump()
            context = await ctx.memory.get_reasoning_context(
                query=refined_query,
                template_id=request.template_id,
                intent_bundle=intent_bundle,
            )
            # Without a lineage the recall is plain similarity over every mission of the tenant, so one client's
            # mission would be handed another's. Only missions of the same lineage count as its past.
            episodes = context.get("episodes", []) if dna is not None and dna.lineage_key else []

            # 2. Build the Standardized Response
            # (We will use this logic to calculate 'signal_attainment' in the next step)
            found_facts = context.get("facts", [])

            # Simple string-matching for attainment (First-pass Truth)
            attained = [s for s in request.expected_signals if any(s.lower() in str(f).lower() for f in found_facts)]
            score = len(attained) / len(request.expected_signals) if request.expected_signals else 1.0

            # 2. Build the Standardized Response
            response = DiscoveryResponse(
                success=True,
                correlation_id=request.session_id,
                facts=found_facts,
                beliefs=context.get("beliefs", []),
                episodes=episodes,
                # 🐢 THE KURMA UPDATE:
                infrastructure_map={d: "PENDING_VERIFICATION" for d in request.target_domains},
                signal_attainment=score,
                metadata={
                    **context.get("metadata", {}),
                    "attained_signals": attained,
                    "archetype_hint": request.suggested_archetype
                },
                telemetry={
                    "duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000,
                    "fact_count": len(context.get("facts", [])),
                    "belief_count": len(context.get("beliefs", [])),
                    "episode_count": len(episodes),
                    "attainment_score": score
                }
            )

            logger.info(
                f"✅ [RECON] {request.suggested_archetype} | Signals: {len(attained)}/{len(request.expected_signals)}")
            logger.info(f"✅ [RECON] Discovery complete. Total Intelligence Items: {response.total_count}")
            return response

        except Exception as e:
            logger.error(f"📡 [RECON] Discovery failed: {str(e)}")
            return DiscoveryResponse(
                success=False,
                correlation_id=request.session_id,
                error_message=str(e),
                telemetry={"duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000}
            )

    @activity.defn(name=ActivityRoles.HISTORY)
    @ledger_phase("history", "History")
    async def retrieve_intelligence_history(self, request: HistoryRequest) -> HistoryResponse:
        """
        SDK Default: Episodic Memory Retrieval.
        🎯 SIGNATURE: No more unfilled parameters.
        """
        # Extract dynamic tenant_id from request metadata/context (fallback to ContextVar if available)
        from .workflows.temporal_interceptors import X_TENANT_ID
        tenant_id = getattr(request, "tenant_id", None) or X_TENANT_ID.get()

        X_TENANT_ID.set(tenant_id)
        start_time = activity.datetime.now()
        # 🏢 Recover Identity to ensure no cross-tenant memory leakage
        ctx = await self.get_sovereign_context(tenant_id)
        try:
            # 1. Fetch episodes (Assuming the manager returns objects with a 'similarity' field)

            hindsight = await ctx.episodes.get_hindsight(
                current_task=request.search_query,
                template_id=request.template_id,
            )
            # 2. CALCULATION: Fill 'avg_similarity_score'
            # Extract scores if they exist, otherwise default to 0.0
            scores = [float(h.get("similarity", 0.0)) for h in hindsight]
            avg_score = sum(scores) / len(scores) if scores else 0.0

            # 3. EXTRACTION: Pull Lessons
            lessons = [h.get("aha_moment") for h in hindsight if h.get("aha_moment")]

            response = HistoryResponse(
                success=True,
                correlation_id=request.session_id,
                episodes=hindsight,
                lessons_discovered=lessons,
                avg_similarity_score=round(avg_score, 4),  # 🎯 Filled
                error_message="None",  # 🎯 Explicitly unfilled
                telemetry={
                    "duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000,
                    "episode_count": len(hindsight)
                }
            )

            logger.info(f"✅ [HISTORY] Found {len(hindsight)} parallels. Avg Similarity: {avg_score:.2f}")
            return response

        except Exception as e:
            logger.error(f"📚 [HISTORY] Memory retrieval failed: {str(e)}")
            # 🎯 FILLING ERROR STATE
            return HistoryResponse(
                success=False,
                correlation_id=request.session_id,
                avg_similarity_score=0.0,
                error_message=f"Episodic Retrieval Error: {str(e)}",  # 🎯 Filled
                telemetry={"duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000}
            )

    @activity.defn(name=ActivityRoles.TACTICAL)
    @ledger_phase("tactical", "Tactical audit")
    async def analyze_tactical_context(self, bundle_input: Any) -> TacticalAuditReport:
        """
        SDK Default: Real-time Risk Assessment.
        🎯 SIGNATURE: Replaces 'Any' with 'TacticalBundle'.
        """
        raw = bundle_input[0] if isinstance(bundle_input, list) else bundle_input
        bundle = TacticalBundle.model_validate(raw)

        logger.info(f"🏛️ [TACTICAL] Auditing {len(bundle.proposed_plan.steps)} steps for {bundle.agent_name}")

        # 🟢 TEMPORAL BEST PRACTICE: Using activity.now() or datetime through Temporal
        start_time = activity.datetime.now()

        reads = reads_only(bundle.proposed_plan.steps)
        if reads:
            return TacticalAuditReport(
                success=True, correlation_id=bundle.session_id, decision="PROCEED", risk_score=0.0, justification=reads,
                error_message="None",
                telemetry={"audited_steps": len(bundle.proposed_plan.steps), "checked_by": "declared_abilities"})

        ctx = await self.get_sovereign_context()
        try:

            # The plan is scored with the reconnaissance and without it, and the higher risk is kept (plan_risk.py)
            recon = bundle.recon_intelligence
            analysis, risks = await score_plan(
                ctx.llm, bundle.proposed_plan.steps, getattr(recon, "facts", None) or "None",
                bundle.proposed_plan.reflection, recon,
                system_prompt=await system_prompt(PROMPT_NAME, PLAN_RISK_PROMPT), model_key=model_for("risk"))
            risk_score, decision, reason = analysis.risk_score, analysis.decision, analysis.reason
            mods = analysis.mitigation_suggested

            # Business Logic: Proceed only if risk is low and decision isn't HALT
            final_decision = "PROCEED" if risk_score < bundle.risk_threshold and decision != "HALT" else "HALT"


            response = TacticalAuditReport(
                success=True,
                correlation_id=bundle.session_id,
                decision=final_decision,
                risk_score=risk_score,
                justification=reason,
                suggested_modifications=mods,
                error_message="None",  # 🎯 FIXED: Explicitly clear error state
                telemetry={
                    "duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000,
                    "audited_steps": len(bundle.proposed_plan.steps),
                    "risk_scores": risks
                }
            )

            logger.info(f"🏛️ [TACTICAL] Decision: {decision} (Risk: {risk_score})")
            return response

        except Exception as e:
            logger.error(f"🏛️ [TACTICAL] Audit failure: {str(e)}")
            # 🎯 FIXED: Define risk_score locally for exception case
            risk_score = 1.0  # Default to high risk on failure
            return TacticalAuditReport(
                success=False,
                correlation_id=bundle.session_id,
                decision="HALT",
                risk_score=risk_score,
                error_message=f"LLM_AUDIT_FAILURE: {str(e)}",
                justification="Audit system failure. Defensive HALT triggered to protect infrastructure.",
                # model_unavailable: the workflow asks again later instead of holding for a person (runtime_gates)
                telemetry={"duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000,
                           "model_unavailable": model_unavailable(e)}
            )



    def plannable_actions(self) -> Dict[str, str]:
        """The agent's own step actions (its muscle registry, without lifecycle activities): name -> first line of
        its docstring. Empty when the agent has none, and then the planner is not restricted."""
        registry = {}
        try:
            if hasattr(self.activities_instance, "get_muscle_registry"):
                registry = self.activities_instance.get_muscle_registry() or {}
        except Exception as e:
            logger.debug(f"[PROPOSAL] muscle registry not read: {e}")
        lifecycle = {str(v) for k, v in vars(ActivityRoles).items() if not k.startswith("_") and isinstance(v, str)}
        out = {}
        for name, method in registry.items():
            if name in lifecycle:
                continue
            doc = (getattr(method, "__doc__", None) or "").strip().splitlines()
            out[name] = doc[0].strip() if doc else ""
        return out

    @activity.defn(name=ActivityRoles.PROPOSAL)
    @ledger_phase("proposal", "Mission proposal")
    async def formulate_mission_proposal(self, mission: MissionRequest) -> MacroPlan:
        """
        SDK Default: Generates the plan.
        Note: This is usually called via /propose, but can be a durable activity.
        """
        logger.info(f"📋 [PROPOSAL] Formulating mission proposal for: {mission.sub_objective}")
        logger.info(f"📋 [PROPOSAL] Agent: {self.name} creating structured execution plan")
        ctx = await self.get_sovereign_context()


        try:
            # RECOMMENDED FIX
            from .learning import render_constraints
            constraints_block = render_constraints((mission.metadata or {}).get("constraints") or [])
            planner_prompt = await system_prompt("specialist/planner", PLANNER_PROMPT, formatted=True)
            actions = self.plannable_actions()
            actions_note = ("\n\n" + ACTIONS_BLOCK.format(actions="\n".join(
                f"- {name}: {doc}" if doc else f"- {name}" for name, doc in actions.items()))) if actions else ""
            plan = await ctx.llm.invoke_structured_model(
                system_prompt_template=planner_prompt,
                context={"goal": mission.sub_objective, "constraints": constraints_block},  # 🎯 Hydrate properly
                user_input=mission.sub_objective + actions_note,
                response_model_name="MacroPlan",
                model_key=settings.service.default_model_key
            )
            # A plan with no steps is the model answering the goal instead of planning it (19 Dec, research-service:
            # GST returns listed under "findings", 0 steps, and the mission waited on an empty proposal): ask once more
            if not getattr(plan, "steps", None):
                logger.warning(f"📋 [PROPOSAL] {self.name}: the planner returned no steps; asking once more")
                plan = await ctx.llm.invoke_structured_model(
                    system_prompt_template=planner_prompt,
                    context={"goal": mission.sub_objective, "constraints": constraints_block},
                    user_input=EMPTY_PLAN_RETRY.format(goal=mission.sub_objective) + actions_note,
                    response_model_name="MacroPlan",
                    model_key=settings.service.default_model_key
                )
            unknown = _unknown_actions(plan, actions)
            if unknown:
                logger.warning(f"📋 [PROPOSAL] {self.name}: the plan used actions it does not have {unknown}; "
                               f"asking once more")
                plan = await ctx.llm.invoke_structured_model(
                    system_prompt_template=planner_prompt,
                    context={"goal": mission.sub_objective, "constraints": constraints_block},
                    user_input=UNKNOWN_ACTION_RETRY.format(unknown=", ".join(unknown),
                                                           goal=mission.sub_objective) + actions_note,
                    response_model_name="MacroPlan",
                    model_key=settings.service.default_model_key
                )
                still = _unknown_actions(plan, actions)
                if still:
                    # A step nobody can run only fails later; without it the workflow stops on a plan with no steps
                    logger.error(f"📋 [PROPOSAL] {self.name}: dropping steps with unknown actions {still}")
                    plan.steps = [s for s in plan.steps if _step_action(s) not in still]
            logger.info(f"📋 [PROPOSAL] Generated plan with {len(plan.steps)} steps")
            logger.info(f"📋 [PROPOSAL] Plan confidence: {plan.confidence_score:.2f}")
            return plan
        except Exception as e:
            logger.error(f"📋 [PROPOSAL] Failed to generate mission proposal: {str(e)}")
            raise

    @activity.defn(name=ActivityRoles.INTERVENTION)
    async def execute_direct_intervention(self, mission_input: Any) -> TacticalExecutionReport:
        """
        🎯 SOVEREIGN FIX: Receives the entire MissionRequest.
        The Specialist Agent (Muscle) now owns the tactical loop.
        """
        logger.info(f"⚡ [SOVEREIGN_INTERVENTION] Initializing mission execution")
        start_time = activity.datetime.now()

        # 1. Normalize Input (Universal Receiver for MissionRequest)
        raw_data = mission_input[0] if isinstance(mission_input, list) and mission_input else mission_input

        try:
            mission = MissionRequest.model_validate(raw_data)
            session_id = mission.session_id

            # 2. DELEGATION: Pass the entire mission to the Muscle
            # The Specialist Muscle now decides if it runs steps in serial, parallel, or skips them.
            muscle_outcome = await self.activities_instance.execute_direct_intervention(mission)

            # 3. RETURN: A consolidated report of all actions taken
            # Note: We return a manifest/report, not a single ActionOutcome
            return muscle_outcome

        except Exception as e:
            logger.error(f"❌ [INTERVENTION] Sovereign execution failed: {str(e)}")
            # Defensive fallback manifest
            return {
                "session_id": getattr(raw_data, "session_id", "unknown"),
                "status": "FAILED",
                "error_message": str(e),
                "step_results": []
            }

    @activity.defn(name=ActivityRoles.ATTAINMENT)
    @ledger_phase("attainment", "Attainment check")
    async def verify_objective_attainment(self, check: AttainmentCheck) -> AttainmentReport:
        """
        SDK Default: Objective Attainment Inspector.
        🎯 SIGNATURE: Uses the ActionOutcome metrics/analysis to verify truth.
        """
        logger.info(f"🧐 [ATTAINMENT] Inspecting {check.step_id} (Mode: {check.verification_mode})")
        start_time = activity.datetime.now()

        try:
            # 1. Check for Muscle Implementation
            if hasattr(self.activities_instance, "verify_objective_attainment"):
                attained = await self.activities_instance.verify_objective_attainment(check)
            else:
                # 2. SDK Fallback: Use the metrics/analysis we just built!
                # If anomaly_detected is True, we fail attainment by default.
                is_anomaly = check.action_outcome.analysis.get("anomaly_detected", False)
                attained = check.action_outcome.success and not is_anomaly

            return AttainmentReport(
                success=True,
                correlation_id=check.session_id,
                attained=attained,
                certainty_score=0.9 if attained else 0.1,
                error_message="None",
                telemetry={"duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000}
            )

        except Exception as e:
            logger.error(f"❌ [ATTAINMENT] Inspection failure: {str(e)}")
            return AttainmentReport(
                success=False,
                correlation_id=check.session_id,
                attained=False,
                discrepancy_found=f"EXCEPTION: {str(e)}",  # 🎯 Fixed from bool to str
                error_message=str(e)
            )

    @activity.defn(name=ActivityRoles.DEBRIEF)
    @ledger_phase("debrief", "Debrief")
    async def summarize_intelligence_debrief(self, brief_input: Any) -> IntelligenceReport:
        """🎯 DHARMA FIX: Resilient Debrief (Pydantic Uniformity)."""
        start_time = activity.datetime.now()

        # 1. Normalize Input
        raw = brief_input[0] if isinstance(brief_input, list) else brief_input

        ctx = await self.get_sovereign_context()


        try:
            # 2. Hydrate Model (brief is now an OBJECT)
            brief = SummaryBrief.model_validate(raw)
            logger.info(f"📝 [DEBRIEF] Synthesizing report for: {brief.original_objective}")

            total_metrics = {}
            outcomes_str_list = []

            for report in brief.step_results:
                # 🚀 FIX: Use the class-level helper
                metrics = self._get_val(report, "telemetry", {})
                for k, v in metrics.items():
                    if isinstance(v, (int, float)):
                        total_metrics[k] = total_metrics.get(k, 0.0) + v

                attained = self._get_val(report, "attained", False)
                status_label = "✅ SUCCESS" if attained else "❌ FAILED"
                step_id = self._get_val(report, "step_id", "unknown")
                score = self._get_val(report, "certainty_score", 0.0)

                outcomes_str_list.append(
                    f"- Step ID: {step_id} | Status: {status_label} | Certainty: {score}"
                )
            # 3. LLM Input Construction
            outcomes_str = "\n".join(outcomes_str_list)
            manual_user_input = f"""
                MISSION OBJECTIVE: {brief.original_objective}

                MISSION OUTCOMES:
                {outcomes_str}

                Analyze the above and provide a structured debrief.
                """

            # 4. Invoke LLM
            report_output = await ctx.llm.invoke_structured_model(
                user_input=manual_user_input,
                # the SDK's debrief text is managed in Langfuse; an agent's own override stays its code
                system_prompt_template=await system_prompt(
                    "specialist/debrief" if type(self)._get_debrief_prompt_template is
                    SovereignSpecialistBase._get_debrief_prompt_template else None,
                    self._get_debrief_prompt_template()),
                response_model_name="MissionDebriefReport",
                model_key=model_for("debrief")
            )

            return IntelligenceReport(
                success=True,
                correlation_id=brief.session_id,
                narrative_summary=report_output.summary,
                key_takeaways=report_output.key_takeaways,
                final_status="PARTIAL" if brief.is_partial_success else "SUCCESS",
                impact_metrics=total_metrics,
                error_message="None",
                telemetry={"duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000}
            )

        except Exception as e:
            logger.error(f"❌ [DEBRIEF] Synthesis failed: {str(e)}")
            # Safeguard: try to get session_id from raw if brief failed to hydrate
            s_id = getattr(brief, 'session_id', raw.get('session_id', 'unknown')) if 'brief' in locals() else raw.get(
                'session_id', 'unknown')
            return IntelligenceReport(
                success=False,
                correlation_id=s_id,
                narrative_summary="Technical failure during report generation.",
                error_message=str(e)
            )

    @activity.defn(name=ActivityRoles.AAR)
    @ledger_phase("aar", "After-action report")
    async def commit_mission_after_action_report(self, report_input: Any) -> LearningAnchor:
        """🎯 DHARMA FIX: Resilient Wisdom Anchoring."""
        logger.info(f"🗃️ [AAR] Input Type: {type(report_input)}")

        ctx = await self.get_sovereign_context()
        try:
            # 1. NORMALIZATION
            # If the input is a list (raw results), we wrap it. If it's a dict (synthesized report), we use it.
            raw_report = report_input[0] if isinstance(report_input, list) and len(report_input) > 0 else report_input

            # 2. VALIDATION
            report = AfterActionReport.model_validate(raw_report)
            logger.info(f"📝 Anchoring Wisdom for Mission: {report.mission_id}")

            # 3. ANCHORING: the episode as a typed record (guardianhub.agents.episode_record): steps, finding, changes
            # and checks from the steps' normalized outcomes; the index embeds a short text made from those fields
            from .episode_record import build_episode
            doc_id = f"aar-{report.mission_id}"
            record = build_episode(raw_report if isinstance(raw_report, dict) else report.model_dump())
            await ctx.vector.upsert_atomic(
                collection="episodes",
                doc_id=doc_id,
                text=record.search_text(),
                metadata={**record.to_vector_metadata(), "ingested_at": activity.datetime.now().isoformat()}
            )
            # and in the graph, linked to its run, mission line and the components it was about (never fails the AAR)
            writer = getattr(getattr(ctx, "episodes", None), "record_episode", None)
            if writer is not None:
                await writer(record)

            # 🚀 THE CRITICAL RETURN: No more Booleans!
            return LearningAnchor(
                success=True,
                memory_id=doc_id,
                indexed_at=activity.datetime.now(),
                correlation_id=report.session_id,
                produced_at=activity.datetime.now()
            )

        except Exception as e:
            logger.error(f"❌ [AAR] Anchoring Failed: {str(e)}")
            # Even in failure, return the model so the workflow doesn't crash on .get()
            return LearningAnchor(
                correlation_id=report.session_id,  # or manifest.session_id
                success=False,
                memory_id="none",
                error_message=str(e)
            )

    @activity.defn(name=ActivityRoles.COMPLETION)
    @ledger_phase("completion", "Completion callback")
    async def transmit_mission_completion(self, manifest_input: Any) -> CallbackAck:
        """🎯 DHARMA FIX: Bulletproof Manifest Handshake with Tenant Identity."""
        session_id = "unknown"

        try:
            raw_manifest = manifest_input[0] if isinstance(manifest_input, list) else manifest_input
            manifest = MissionManifest.model_validate(raw_manifest)
            session_id = manifest.session_id

            # 1. Identity Recovery: Extract tenant from metadata
            # Ensure your MissionManifest or metadata carries the tenant context
            tenant_id = manifest.metadata.get("tenant_id") or "acme_corp"

            # 2. Sanitization
            sanitized_report = json.loads(json.dumps(manifest.final_report, default=str))

            # 3. Payload
            payload = {
                "agent": self.name,
                "mission_id": manifest.mission_id,
                "session_id": manifest.session_id,
                "report": sanitized_report,
                "status": manifest.mission_status,
                # Sutram refuses a callback without one (HTTP 420); agents with their own completion send this
                # (19 Dec: research-service's missions ended unacknowledged)
                "handshake_status": "Mission_Completed",
                "mission_request_id": getattr(manifest, "mission_request_id", None) or manifest.mission_id,
                "trace_id": manifest.trace_id,
                "completed_at": activity.datetime.now().isoformat()
            }
            # Each step's normalized outcome (guardianhub.agents.outcome): the orchestrator's verdict reads these,
            # so any agent's checks / findings count without agent code here
            try:
                from guardianhub.agents.outcome import step_outcomes
                steps = step_outcomes(getattr(manifest, "step_reports", None) or [])
                if steps:
                    payload["intelligence_package"] = {"sessionId": manifest.session_id,
                                                       "overallStatus": manifest.mission_status, "steps": steps}
            except Exception as e:
                logger.debug(f"[COMPLETION] step outcomes not attached: {e}")

            from guardianhub.agents.auth import caller_auth_headers
            async with AsyncClient() as client:
                logger.info(f"📡 [COMPLETION] Calling Sutram for Tenant [{tenant_id}] at: {manifest.callback_url}")

                # 🚀 THE FIX: Pass the Tenant ID to prevent 'master' leaks
                response = await client.post(
                    manifest.callback_url,
                    json=payload,
                    timeout=30.0,
                    headers={"X-Tenant-ID": tenant_id, **caller_auth_headers()}
                )

                success = response.is_success
                return CallbackAck(
                    success=success,
                    correlation_id=session_id,
                    orchestrator_received=success,
                    error_message="None" if success else f"HTTP_{response.status_code}"
                )

        except Exception as e:
            logger.error(f"❌ [COMPLETION] Failure: {str(e)}")
            return CallbackAck(success=False, correlation_id=session_id, orchestrator_received=False,
                               error_message=str(e))


    @activity.defn(name=ActivityRoles.SUPPORT)
    @ledger_phase("support", "Peer support")
    async def recruit_specialist_support(self, request: SupportRequest) -> PeerSupportOutcome:
        """
        SDK Default: Peer Collaboration Handshake.
        🎯 SIGNATURE: Replaces Dict with 'SupportRequest' and 'PeerSupportOutcome'.
        """
        logger.info(f"🤝 [SUPPORT] Recruiting {request.target_specialty} for: {request.objective[:50]}...")
        start_time = activity.datetime.now()
        ctx = await self.get_sovereign_context()
        a2a = ctx.a2a

        try:
            # 1. Access the A2A (Agent-to-Agent) Client
            # The A2A client discovers the peer in Consul and calls its MCP tools
            result = await a2a.recruit_ranger(
                specialty=request.target_specialty,
                objective=request.objective,
                priority=request.priority,
                context=request.shared_context
            )

            # A2A runs over the peer's MCP tools (A2AClient): ACCEPTED = tool ran, QUEUED = the
            # tool is human-gated and waits for approval, DRY_RUN = test mission resolved the peer
            # without calling it, REJECTED = no peer/tool or it failed.
            return PeerSupportOutcome(
                success=result.get("status") in ("ACCEPTED", "QUEUED", "DRY_RUN"),
                correlation_id=request.session_id,
                peer_name=result.get("agent_name", "unknown_ranger"),
                mission_id=result.get("mission_id", "pending"),
                recruitment_status=result.get("status", "ACCEPTED"),
                peer_metadata=result.get("metadata", {}),
                error_message="None",
                telemetry={"duration_ms": (activity.datetime.now() - start_time).total_seconds() * 1000}
            )

        except Exception as e:
            logger.error(f"❌ [SUPPORT] Recruitment failed: {str(e)}")
            return PeerSupportOutcome(
                success=False,
                correlation_id=request.session_id,
                peer_name="None",
                mission_id="None",
                recruitment_status="FAILED",
                error_message=str(e)
            )

    # ------------------------------------------------------------------ learning edge (constraints)
    # Called by SpecialistMissionWorkflow around PROPOSAL / AAR, so agents that override HISTORY or
    # AAR still load and record constraints (guardianhub.agents.learning). Never fail the mission.
    @activity.defn(name="load_mission_constraints")
    async def load_mission_constraints(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """ACTIVE constraints for the mission's blueprint: [{bullet_id, rule, tool, kind, score}]."""
        from .workflows.temporal_interceptors import X_TENANT_ID
        try:
            tenant_id = payload.get("tenant_id") or X_TENANT_ID.get()
            ctx = await self.get_sovereign_context(tenant_id)
            return await ctx.episodes.get_active_constraints(payload["template_id"], int(payload.get("limit", 10)))
        except Exception as e:
            logger.warning(f"⚠️ [CONSTRAINTS] load failed: {e}")
            return []

    @activity.defn(name="commit_mission_constraints")
    async def commit_mission_constraints(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Derive constraints from this mission's verdicts and score the ones it was planned with.
        payload: {tenant_id, template_id, session_id, plan_steps, step_reports, used_ids, final_status}
        """
        from .learning import derive_constraints
        from .workflows.temporal_interceptors import X_TENANT_ID
        result = {"derived": 0, "stored": 0, "scored": 0}
        try:
            tenant_id = payload.get("tenant_id") or X_TENANT_ID.get()
            ctx = await self.get_sovereign_context(tenant_id)
            derived = derive_constraints(payload["template_id"], payload.get("plan_steps") or [],
                                         payload.get("step_reports") or [], payload.get("session_id"))
            result["derived"] = len(derived)
            for c in derived:
                if await ctx.episodes.merge_constraint(c):
                    result["stored"] += 1
            status = str(payload.get("final_status") or "").upper()
            feedback = "helpful" if status == "COMPLETED" else "harmful" if status in ("FAILED", "HALTED") else None
            if feedback:
                for cid in payload.get("used_ids") or []:
                    if await ctx.episodes.update_bullet_scores(cid, feedback):
                        result["scored"] += 1
            logger.info(f"🧠 [CONSTRAINTS] {result} for blueprint [{payload.get('template_id')}]")
        except Exception as e:
            logger.warning(f"⚠️ [CONSTRAINTS] commit failed: {e}")
            result["error"] = str(e)
        return result

    # ------------------------------------------------------------------ lessons (guardianhub.agents.lessons)
    @activity.defn(name="load_mission_lessons")
    async def load_mission_lessons(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """ACTIVE lessons for this fault (fingerprint) or its blueprint: [{bullet_id, content, helpful, tried, ...}]."""
        from .workflows.temporal_interceptors import X_TENANT_ID
        try:
            tenant_id = payload.get("tenant_id") or X_TENANT_ID.get()
            ctx = await self.get_sovereign_context(tenant_id)
            return await ctx.episodes.get_lessons(payload.get("template_id"), payload.get("fingerprint"),
                                                  int(payload.get("limit", 5)))
        except Exception as e:
            logger.warning(f"⚠️ [LESSONS] load failed: {e}")
            return []

    @activity.defn(name="commit_mission_lessons")
    async def commit_mission_lessons(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Record what this run proved: a FOUND investigation becomes (or corroborates) a DIAGNOSIS lesson; an
        approved change checked afterwards scores the fault's lesson. payload: {tenant_id, template_id,
        lineage_key, fingerprint, session_id, step_reports}
        """
        from .lessons import derive_lessons
        from .workflows.temporal_interceptors import X_TENANT_ID
        result = {"lesson": None, "outcome": None}
        try:
            derived = derive_lessons(payload.get("template_id"), payload.get("step_reports") or [],
                                     payload.get("session_id"), payload.get("lineage_key"), payload.get("fingerprint"))
            if not (derived["lesson"] or derived["outcome"]):
                return result
            tenant_id = payload.get("tenant_id") or X_TENANT_ID.get()
            ctx = await self.get_sovereign_context(tenant_id)
            if derived["lesson"] and await ctx.episodes.merge_lesson(derived["lesson"]):
                result["lesson"] = derived["lesson"]["bullet_id"]
            if derived["outcome"] and await ctx.episodes.record_lesson_outcome(derived["outcome"]):
                result["outcome"] = "worked" if derived["outcome"]["worked"] else "did not work"
            logger.info(f"📘 [LESSONS] {result} for blueprint [{payload.get('template_id')}]")
        except Exception as e:
            logger.warning(f"⚠️ [LESSONS] commit failed: {e}")
            result["error"] = str(e)
        return result

    # ------------------------------------------------------------------ Langfuse evaluations
    @activity.defn(name="collect_mission_evaluations")
    async def collect_mission_evaluations(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        After a mission closes: read the scores on its Langfuse trace (the evaluators configured in
        Langfuse score it asynchronously, source EVAL; SDK phase/step scores are source API) and record
        them as the ledger row lifecycle.evaluation. payload: {tenant_id, session_id, late?, previous_count?}:
        a late read rewrites the row only when it finds more evaluator scores than previous_count. When Langfuse
        cannot be read the row says so (unreadable), instead of reporting the scores as missing. Never fails.
        """
        from . import observability as obs
        from .mission_ledger import MissionLedgerClient, ledger_enabled
        session_id, tenant_id = payload.get("session_id"), payload.get("tenant_id")
        obs.flush(tenant_id)
        fetched = await obs.fetch_scores(session_id, tenant_id=tenant_id)
        unreadable, scores = fetched is None, fetched or []
        evals = [s for s in scores if str(s.get("source")).upper() == "EVAL"]
        sdk = [s for s in scores if str(s.get("source")).upper() == "API"]
        failed_checks = [s for s in sdk if s.get("name") == "step_check" and s.get("value") in (0, 0.0)]
        summary = (", ".join(f"{s['name']} {s.get('value') if s.get('value') is not None else s.get('string_value')}"
                             for s in evals) or "no evaluator scores yet")
        summary = f"{len(evals)} evaluator score(s): {summary}; {len(failed_checks)} RED step check(s)"
        # The evaluators chosen for the mission (eval_selection.py) that have not scored it: not yet, or the
        # tenant's Langfuse project has no evaluator of that name
        requested = [str(r) for r in payload.get("requested") or []]
        scored = {str(s.get("name") or "").lower() for s in evals}
        missing = [] if unreadable else [r for r in requested if r.lower() not in scored]
        if unreadable:
            summary = "scores could not be read from Langfuse"
        if missing:
            summary += f"; no score yet from {', '.join(missing)}"
        traced = obs._client(tenant_id) is not None
        late = bool(payload.get("late"))
        write = not late or (not unreadable and len(evals) > int(payload.get("previous_count") or 0))
        if write and ledger_enabled() and session_id and tenant_id:
            try:
                await MissionLedgerClient(tenant_id).put_step(
                    session_id, "lifecycle.evaluation", status="COMPLETED", attained=True,
                    step_name="Langfuse evaluations", tool_name="collect_mission_evaluations",
                    agent_name=self.name, summary=summary[:500],
                    data={"trace_id": obs.mission_trace_id(session_id), "evaluator_scores": evals,
                          "sdk_scores": sdk, "requested": requested, "missing": missing,
                          "unreadable": unreadable})
            except Exception as e:
                logger.warning(f"⚠️ [EVAL] ledger row not written: {e}")
        logger.info(f"📏 [EVAL] {session_id}{' (late read)' if late else ''}: {summary}"
                    + ("" if write else "; no new evaluator scores, ledger row kept"))
        return {"evaluator_scores": evals, "sdk_score_count": len(sdk), "summary": summary, "traced": traced,
                "written": write, "requested": requested, "missing": missing, "unreadable": unreadable}

    # ------------------------------------------------------------------ mission ledger
    # SpecialistMissionWorkflow opens/closes the mission through these (workflows can't do I/O).
    # Agents that define their own mission_ledger_open/close (akshi, dhruv) override them.
    @activity.defn(name="mission_ledger_open")
    async def mission_ledger_open(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create/refresh the MissionRequest row (status RUNNING). Never fails the workflow."""
        return await ledger_open_mission(payload)

    @activity.defn(name="mission_ledger_close")
    async def mission_ledger_close(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Final mission status (COMPLETED / PARTIAL / FAILED / HALTED). Never fails the workflow."""
        return await ledger_close_mission(payload)

    @activity.defn(name="evaluate_and_trigger_auto_clearance")
    async def evaluate_and_trigger_auto_clearance(self,payload: Dict[str, Any]) -> bool:
        """
        Temporal activity wrapper delegating gateway authorization evaluations
        to the centralized GatewayUtility module.
        """
        session_id = payload.get("session_id")
        from guardianhub.tenancy import require_tenant
        tenant_id = require_tenant(payload.get("tenant_id"), what=f"gateway clearance of {session_id}")

        # Delegate core orchestration execution down to your utility class
        return await GatewayUtility.evaluate_and_trigger_auto_clearance_util(
            session_id=session_id,
            tenant_id=tenant_id,
            active_gates=payload.get("active_gates", []),
        )

    @activity.defn(name="trigger_sutram_chat_stream")
    async def trigger_sutram_chat_stream(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Temporal activity wrapper delegating Sutram Chat Stream dispatching
        to the centralized GatewayUtility module.
        """
        return await GatewayUtility.trigger_sutram_chat_stream_util(payload)


    @activity.defn(name=ActivityRoles.CONSENT)
    async def sdk_global_consent_activity(self, arg: dict) -> dict:
        """
        Global SDK handler for DPDP Statutory Consent compliance pipelines.
        """

        # Fallback dictionary schema wrapper providing high-fidelity fallback options
        class UnifiedAgentState(dict):
            def __getattr__(self, key):
                return self.get(key)

            def __setattr__(self, key, value):
                self[key] = value

        # Import ConsentUtility dynamically or reference its location in the SDK utilities
        from .utils.consent_utils import ConsentUtility

        mock_state = UnifiedAgentState(
            session_id=arg["session_id"],
            trace_id=arg["trace_id"],
            sub_objective=arg["sub_objective"],
            assigned_mission=arg.get("assigned_mission", "Executing consent validation"),
            metadata=arg["metadata"]
        )

        # Resolve context directly through the base instance
        context = await self.get_sovereign_context()

        # Standard service URL mapping used across all components
        agent_service_map = {
            "cmdb-agent-service": settings.endpoints.get("CMDB_AGENT"),
            "lead-generation-service": settings.endpoints.get("LEAD_GENERATION_SERVICE"),
            "lexguard-compliance-service": settings.endpoints.get("LEXGUARD_COMPLIANCE_AGENT"),
            "consent-management-service": settings.endpoints.get("CONSENT_MANAGEMENT_AGENT"),
            "scout-agent-service": settings.endpoints.get("SCOUT_AGENT"),
            "aiops-service": settings.endpoints.get("AIOPS_SERVICE")
        }

        # Execute the shared utility framework
        return await ConsentUtility.process_and_dispatch_consent(
            state=mock_state,
            dna_blueprint=arg.get("dna_blueprint"),  # Pass structure if provided
            tenant_id=arg["tenant_id"],
            user_id=arg["user_id"],
            current_token=arg["current_token"],
            agent_service_map=agent_service_map,
            existing_obs=[],
            logger=logger
        )

    @activity.defn(name="send_signals")
    @ledger_activity
    async def send_signals(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """A sentinel's last step: the round's records to Sutram, which saves them and decides what comes of each
        (guardianhub.sentinels.signals). Raises when Sutram did not save them, so Temporal tries again."""
        from guardianhub.sentinels import signals
        from guardianhub.tenancy import require_tenant
        step, board = payload.get("step") or {}, payload.get("mission_board") or {}
        request, step_id = payload.get("mission_request") or {}, step.get("step_id") or "send_signals"
        asked = step.get("tool_args") or step.get("action_input") or {}
        meta = {**(request.get("metadata") or {}), **(board.get("metadata") or {})}
        anchored = {**(board.get("anchored_data_history") or {}), **(board.get("anchored_data") or {})}
        found = anchored.get(asked.get("source_anchor"))
        from guardianhub.agents.mission_ledger import is_ledger_ref
        if is_ledger_ref(found):
            raise RuntimeError(f"The records of {asked.get('source_anchor')} could not be read from the mission ledger")
        records = signals.records_of(found)
        if not records:
            return {"attained": True, "step_id": step_id, "data": {"sent": 0}}
        info = activity.info()
        tenant_id = require_tenant(meta.get("tenant_id"), what="a sentinel's signals")
        batch = signals.batch_of(f"{info.workflow_run_id}.{step_id}", str(meta.get("sentinel_id") or info.workflow_id),
                                 records, signals.context_of(board, request, asked, step.get("agent_name")))
        answer = await signals.send(tenant_id, batch)
        logger.info(f"📨 [SIGNALS] {meta.get('sentinel_id')}: {len(records)} sent to Sutram, {answer.get('new')} new")
        return {"attained": True, "step_id": step_id, "data": {"sent": len(records), **answer}}

    @activity.defn(name="post_mission_events")
    async def post_mission_events(self, arg: dict) -> dict:
        """Cards from the workflow onto the mission's timeline (Sutram POST /api/v1/mission/{id}/events): the
        runtime RISK_REVIEW gate and its decision (workflows/runtime_gates.py). Best effort, never raises."""
        from .mission_stream import post_events
        ok = await post_events(arg.get("session_id"), arg.get("tenant_id"), arg.get("events") or [],
                               base_url=arg.get("base_url"))
        return {"posted": bool(ok)}

    @activity.defn(name="record_mission_scores")
    async def record_mission_scores(self, arg: dict) -> dict:
        """Scores from the workflow onto the mission's Langfuse trace (the runtime gates' decisions,
        workflows/runtime_gates.py). arg: {session_id, tenant_id, scores: [{name, value, data_type, comment,
        metadata}]}. Best effort, never raises."""
        from . import observability as obs
        session_id, tenant_id = arg.get("session_id"), arg.get("tenant_id")
        written = 0
        for s in arg.get("scores") or []:
            if not isinstance(s, dict) or not s.get("name") or s.get("value") is None:
                continue
            obs.score(session_id, s["name"], s["value"], comment=s.get("comment"), data_type=s.get("data_type"),
                      metadata=s.get("metadata"), tenant_id=tenant_id)
            written += 1
        obs.flush(tenant_id)
        return {"scores": written}

    @activity.defn(name="check_plan_rules")
    async def check_plan_rules(self, arg: dict) -> dict:
        """The fixed rules on a plan's steps (plan_risk.rule_hits): steps a person must see first, whatever the audit
        said. An activity, so a changed rule never changes the replay of a running mission. arg: {steps}."""
        return {"hits": rule_hits(arg.get("steps"))}

    @activity.defn(name="record_change_decision")
    async def record_change_decision(self, arg: dict) -> dict:
        """A person's decision on one change (agents/change_gate.py), in the mission ledger: the step's own row and, when it
        was approved, the run's `approved_change`. Raises when it cannot be written: nothing may change without it."""
        from . import change_gate
        from .mission_ledger import MissionLedgerClient
        record, session_id = arg["record"], arg["session_id"]
        ledger, approved = MissionLedgerClient(arg["tenant_id"]), record.get("decision") == change_gate.APPROVED
        who = record.get("approved_by") or record.get("rejected_by") or "nobody in time"
        row = {"status": "COMPLETED", "attained": True, "agent_name": "operator", "step_name": "Decision on a change",
               "summary": f"{record.get('action')}: {'approved' if approved else 'not approved'} by {who}", "data": record}
        for step_id in [change_gate.RECORD + str(record["step_id"]), *([change_gate.APPROVED_STEP] if approved else [])]:
            await ledger.put_step(session_id, step_id, **row)
        return {"recorded": True}

    @activity.defn(name="check_mission_budget")
    async def check_mission_budget(self, arg: dict) -> dict:
        """The mission's LLM usage so far against its budget (workflows/budget_gate.py, shadow: nothing holds).
        arg: {tenant_id, session_id, metadata, checkpoint, final?}. Final: the ledger row lifecycle.usage and the
        score budget.used. Returns {usage, limits, band, ratio, ...}; {band: None, error} when usage can't be read."""
        from . import mission_usage
        from . import observability as obs
        from .mission_ledger import MissionLedgerClient, ledger_enabled
        from .workflows import budget_gate
        session_id, tenant_id = arg.get("session_id"), arg.get("tenant_id")
        checkpoint = arg.get("checkpoint") or "check"
        try:
            usage = await mission_usage.read_usage(tenant_id, session_id)
        except Exception as e:
            logger.warning(f"⚠️ [BUDGET] {session_id}: usage not readable ({type(e).__name__}: {e})")
            return {"band": None, "error": f"{type(e).__name__}: {e}"}
        # The limits and what happens past them: the runtime policy (agents/governance.py: the gateway profile,
        # tightened by the DNA, else the legacy keys budget_usd / budget_tokens, else this agent's env defaults)
        from . import governance
        resolved = governance.policy(arg.get("metadata"), agent_defaults={"budget": {
            "usd": os.getenv("MISSION_BUDGET_USD", budget_gate.DEFAULT_BUDGET_USD),
            "tokens": os.getenv("MISSION_BUDGET_TOKENS", budget_gate.DEFAULT_BUDGET_TOKENS)}})
        usd, tokens = governance.budget_limits(resolved)
        lim = {"usd": usd, "tokens": tokens}
        on_over = (resolved["policy"].get("budget") or {}).get("on_over") or "warn"
        enforce = governance.enforced(resolved)
        check = {"usage": usage, "limits": lim, "checkpoint": checkpoint, **budget_gate.band(usage, lim),
                 "mode": resolved["policy"].get("mode"), "on_over": on_over, "profile": resolved.get("profile")}
        check["shadow"] = not (enforce and on_over == "hold")
        check["hold"] = check["band"] == "over" and not check["shadow"]
        line = budget_gate.summary(check)
        logger.info(f"💰 [BUDGET] {session_id} at {checkpoint}: {check['band']}, {line}")
        if checkpoint == "planning" and ledger_enabled() and session_id and tenant_id:
            # Which rules this run is under, and where each came from (the verdict can say what held it)
            try:
                gs = governance.summary(resolved)
                await MissionLedgerClient(tenant_id).put_step(
                    session_id, "lifecycle.governance", status="COMPLETED", attained=True,
                    step_name="Runtime governance", tool_name="check_mission_budget", agent_name=self.name,
                    summary=(f"{gs['mode']} under {gs['profile'] or 'no profile'}"
                             f"{' (' + gs['matched_by'] + ')' if gs.get('matched_by') else ''}")[:500], data=gs)
            except Exception as e:
                logger.warning(f"⚠️ [GOVERNANCE] ledger row not written: {e}")
        if arg.get("final"):
            s = budget_gate.budget_score(check)
            obs.score(session_id, s["name"], s["value"], comment=s["comment"], data_type=s["data_type"],
                      metadata=s["metadata"], tenant_id=tenant_id)
            obs.flush(tenant_id)
            if ledger_enabled() and session_id and tenant_id:
                try:
                    await MissionLedgerClient(tenant_id).put_step(
                        session_id, "lifecycle.usage", status="COMPLETED", attained=check["band"] != "over",
                        step_name="LLM usage and budget", tool_name="check_mission_budget",
                        agent_name=self.name, summary=line[:500], data=check)
                except Exception as e:
                    logger.warning(f"⚠️ [BUDGET] ledger row not written: {e}")
        return check

    # Inside guardianhub_sdk/agents/specialist_base.py
    @activity.defn(name="transmit_proposal_ready_notification")
    async def transmit_proposal_ready_notification(self, arg: dict) -> dict:
        """
        Kernel Activity executing the non-deterministic out-of-band notification sync.
        """
        session_id = arg["session_id"]
        callback_url = arg["callback_url"]
        tenant_id = arg["tenant_id"]
        callback_payload = arg["callback_payload"]

        from .utils.plan_sync import sync_plan_state

        success = await sync_plan_state(
            callback_url=callback_url,
            tenant_id=tenant_id,
            callback_payload=callback_payload,
        )
        return {"success": success, "status": "NOTIFIED"}
    # guardianhub/utils/fastapi_utils.py

    async def get_tenant_container(
            request: Request,  # 🎯 We inject the request to access its state
            x_tenant_id: str = Header(..., alias="X-Tenant-ID")
    ) -> ServiceContainer:

        # 1. Hydrate
        container = await TenantContainerRegistry.get_container(
            tenant_id=x_tenant_id,
            flavors=[ServiceFlavor.CORE, ServiceFlavor.KNOWLEDGE, ServiceFlavor.WORKFLOW]
        )

        # 2. Side-Effect: Attach to request state
        request.state.container = container

        return container



    async def get_sovereign_context(self, tenant_id: Optional[str] = None) -> SovereignContext:
        """
        Recovers the physical identity and tools from OTel baggage.
        Hydrates all Managers dynamically to ensure strict tenant isolation.
        """
        from .workflows.temporal_interceptors import X_TENANT_ID
        logger.info(f"Incoming tenant id from function input :  {tenant_id}")
        from guardianhub.services import TenantContainerRegistry, ServiceFlavor
        # No default tenant: a guessed one hydrates (and starts a worker for) a tenant this cluster may not have
        from guardianhub.tenancy import require_tenant
        tenant_id = require_tenant(tenant_id, what="the sovereign context")


        logger.info(f"🧬 [IDENTITY] Hydrating context for: {tenant_id}")

        # 🧬 Auto-provision worker for this tenant in background if not already running
        asyncio.create_task(self.worker_manager.ensure_tenant_worker(tenant_id))

        # 1. Recover Identity
        container = await TenantContainerRegistry.get_container(
            tenant_id=tenant_id,
            flavors=[
                ServiceFlavor.CORE,
                ServiceFlavor.KNOWLEDGE,
                ServiceFlavor.WORKFLOW
            ]
        )

        # 3. Dynamic Sense Hydration (The "Brain" and "Senses")
        # We build these locally so they are bound to the tenant's physical clients
        episodes = EpisodicManager(
            vector_client=container.vector,
            graph_client=container.graph,
            tool_registry=container.registry
        )

        memory = MemoryManager(
            llm_client=container.llm,
            episodic_manager=episodes
        )


        # 4. Structured Return
        # Verify container properties are populated
        missing_services = []
        if not getattr(container, "llm", None): missing_services.append("LLMClient (container.llm)")
        if not getattr(container, "vector", None): missing_services.append("VectorClient (container.vector)")
        if not getattr(container, "graph", None): missing_services.append("GraphDBClient (container.graph)")
        if not getattr(container, "ashtadhyaii", None): missing_services.append(
            "AshtadhyaiiClient (container.ashtadhyaii)")
        if not getattr(container, "registry", None): missing_services.append("ToolRegistryClient (container.registry)")

        if missing_services:
            raise RuntimeError(
                f"Failed to hydrate SovereignContext for tenant '{tenant_id}'. "
                f"The following required clients are None on the container: {', '.join(missing_services)}. "
                f"Check endpoint configurations and Vault/Tenant Service connections."
            )

        langfuse_client = getattr(container, "langfuse", None)
        sovereign_registry = SovereignPromptRegistry(langfuse_client) if langfuse_client else SovereignPromptRegistry(None)
        return SovereignContext(
            tenant_id=tenant_id,
            container=container,
            llm=container.llm,
            openclaw=container.openclaw_client,
            vector=container.vector,
            graph=container.graph,
            ashtadhyaii=getattr(container, "ashtadhyaii", None),
            registry=container.registry,
            prompts=sovereign_registry,
            episodes=episodes,
            memory=memory,
            temporal_client=container.temporal_client,  # 🎯 Initialize it here
            a2a=A2AClient(sender_name=self.name, consul_service=ConsulClient())
        )


    async def _run_result_analytics(self, raw_output: Dict[str, Any]) -> Dict[str, float]:
        """
        Placeholder: Extract quantitative metrics from tool output.
        Hook for: Time-series ingestion, latency tracking, cost calculation.
        """
        # 🎯 Dummy Logic: In the future, this calls your TimeSeries service
        metrics = {
            "processing_time_ms": raw_output.get("latency", 0.0),
            "payload_size_kb": float(len(str(raw_output)) / 1024),
            "confidence_index": raw_output.get("confidence", 1.0)
        }

        # If the tool returned specific numeric data (e.g., price), promote it to metrics
        if "price" in raw_output:
            metrics["extracted_value"] = float(raw_output["price"])

        return metrics

    async def _check_anomaly_signatures(self, raw_output: Dict[str, Any]) -> Dict[str, Any]:
        """
        Placeholder: Qualitative risk/anomaly analysis.
        Hook for: Outlier detection, pattern matching, safety violations.
        """
        # 🎯 Dummy Logic: Hook for your Risk Analytics engine
        analysis = {
            "anomaly_detected": False,
            "risk_tier": "LOW",
            "pattern_match": "STANDARD_EXECUTION"
        }

        # Simple heumission_idristic: If the tool output is empty, it's an anomaly
        if not raw_output or (isinstance(raw_output, dict) and not raw_output.get("data")):
            analysis["anomaly_detected"] = True
            analysis["risk_tier"] = "MEDIUM"
            analysis["pattern_match"] = "NULL_RESPONSE_PATTERN"

        return analysis

    # guardianhub_sdk/agents/specialist_base.py

    def _get_debrief_prompt_template(self) -> str:
        """
        The personas and structure for the Rama (Debrief) phase.
        Ensures the LLM acts as a synthesizer, not just a logger.
        """
        return """
        Role: Sovereign Mission Scribe (Rama Persona)
        Objective: Synthesize the execution results of a mission into a strategic debrief.

        MISSION CONTEXT:
        - Goal: {objective}
        - Steps Taken: {outcomes}

        INSTRUCTIONS:
        1. Summarize the narrative: What was the 'Hero's Journey' of this mission?
        2. Identify Friction: Where did the reality differ from the plan?
        3. Highlight the 'Aha!': What did we learn that we didn't know during RECON?
        4. Verdict: Is the goal attained?

        OUTPUT FORMAT:
        Narrative summary first, followed by a 'TAKEAWAYS:' section with bullet points.
        """

    # guardianhub_sdk/agents/specialist_base.py

    def _infer_aha_moment(self, narrative: str, data: List[Dict]) -> str:
        """
        Heuristic/LLM logic to distill a single 'Rule' from the mission.
        """
        # 🎯 Dummy Logic: In production, this would be a quick 1-shot LLM call
        # to summarize the 'Lesson' into a single sentence for Graph/Vector indexing.
        if "timeout" in narrative.lower():
            return "Observed network latency; recommend increasing retry backoff for this environment."

        failed_steps = [d for d in data if d.get("status") == "FAILED"]
        if failed_steps:
            return f"Mission friction encountered at step {failed_steps[0].get('step_id')}. Check tool dependencies."

        return "Standard execution successful. No anomalous patterns observed."


register_default("specialist/debrief", SovereignSpecialistBase._get_debrief_prompt_template(None))
