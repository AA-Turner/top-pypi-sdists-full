from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

class NodeNames(str, Enum):
    """Constants for node names across the Sovereign Agent OS."""
    PREFLIGHT_CHECK = "preflight_check"
    NO_OP_NODE = "no_op_node"
    SUTRAM_DISPATCH = "sutram_dispatch"
    DISPATCH_VALIDATION = "dispatch_validation"
    TACTICAL_PLANNING = "tactical_planning"
    NARASIMHA_AUDIT = "narasimha_audit"
    PLAN_VALIDATION = "plan_validation"
    EXECUTE_TEMPORAL_TOOL = "execute_temporal_tool"
    RUN_AGENT = "run_agent"
    CONSOLIDATE_KNOWLEDGE = "consolidate_knowledge"
    MISSION_CRITIQUE = "mission_critique"
    GENERATE_FALLBACK_RESPONSE = "generate_fallback_response"
    END = "__end__"

class BlockingGateways:
    PROPOSAL = "PROPOSAL"

class HandshakeSignals(str, Enum):

    INITIALIZING = "INITIALIZING"
    PREFLIGHT_EXECUTED = "PREFLIGHT_EXECUTED"
    DISPATCH_EXECUTED = "DISPATCH_EXECUTED"
    DISPATCH_VALIDATION = "DISPATCH_VALIDATION"
    TACTICAL_PLANNING = "TACTICAL_PLANNING"
    NARASIMHA_AUDIT = "NARASIMHA_AUDIT"
    PLAN_VALIDATION = "PLAN_VALIDATION"
    RUN_AGENT = "RUN_AGENT"
    CONSOLIDATE_KNOWLEDGE = "CONSOLIDATE_KNOWLEDGE"
    MISSION_CRITIQUE = "MISSION_CRITIQUE"
    END = "END"

    ERROR = "ERROR"
    FALLBACK = "FALLBACK"
    REJECTED = "REJECTED"
    HALTED = "HALTED"

    # Unified status for Gateways [ Handshake status]  [ Current Status ]-------------------START
    GATEWAY_PENDING = "GATEWAY_PENDING"
    GATEWAY_IN_PROGRESS = "GATEWAY_IN_PROGRESS"
    GATEWAY_APPROVED = "GATEWAY_APPROVED"
    GATEWAY_REJECTED = "GATEWAY_REJECTED"
    GATEWAY_COMPLETED = "GATEWAY_COMPLETED"

    WAITING_FOR_GATEWAY = "WAITING_FOR_GATEWAY"
    WAITING_FOR_COMPLETION = "WAITING_FOR_COMPLETION"
    GATEWAY_CLEARED = "GATEWAY_CLEARED"

    # Unified status for Gateways [ Current Status ]-------------------END



    # --------------START--------------------[ Depricated status ]


    # Proposal progression
    PROPOSAL_REQUESTED = "PROPOSAL_REQUESTED"
    PROPOSAL_DRAFTED = "PROPOSAL_DRAFTED"
    PROPOSAL_PENDING = "PENDING"
    PROPOSAL_APPROVED = "APPROVED"
    PROPOSAL_READY = "PROPOSAL_READY"

    Gateway_PENDING = "PENDING"
    Gateway_INPROGRESS = "IN_PROGRESS"
    Gateway_READY = "READY"

    Gateway_APPROVED = "APPROVED"
    Gateway_REJECTED = "REJECTED"
    # Payment progression
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAYMENT_APPROVED = "PAYMENT_APPROVED"

    # Consent progression
    CONSENT_PENDING = "CONSENT_PENDING"
    CONSENT_APPROVED = "CONSENT_APPROVED"

    # Final Ignition signal from UI
    IGNITION_APPROVED = "IGNITION_APPROVED"
    # --------------END--------------------[ Depricated status ]



    IGNITION = "IGNITION"

    PLAN_READY = "PLAN_READY"
    AGENT_EXECUTED = "AGENT_EXECUTED"
    RESULTS_STABILIZED = "RESULTS_STABILIZED"


class RoutingStrategy(str, Enum):
    """Routing behavior for automatic StateGraph edge wiring."""
    CONDITIONAL_VALIDATION = "conditional_validation"  # Uses state_router.check_validation_result
    CONDITIONAL_CONTINUE = "conditional_continue"      # Uses state_router.should_continue
    CONDITIONAL_CRITIQUE = "conditional_critique"      # Uses state_router.should_chain_new_mission
    DIRECT = "direct"                                  # Direct single edge (add_edge)
    TERMINAL = "terminal"                              # Direct edge to END


class NodeDefinition(BaseModel):
    name: NodeNames
    orchestrator_method: str
    routing_strategy: RoutingStrategy = RoutingStrategy.DIRECT
    allowed_routes: Dict[str, str] = Field(default_factory=dict)
    is_interrupt_point: bool = False


# 🟢 MASTER NODE REGISTRY: Explicitly defines allowed transitions per node
SOVEREIGN_NODE_REGISTRY: Dict[NodeNames, NodeDefinition] = {
    NodeNames.PREFLIGHT_CHECK: NodeDefinition(
        name=NodeNames.PREFLIGHT_CHECK,
        orchestrator_method="preflight_check_node",
        routing_strategy=RoutingStrategy.CONDITIONAL_VALIDATION,
        #is_interrupt_point=True,  # ⏸️ Air-lock pause point
        allowed_routes={
            "continue": NodeNames.SUTRAM_DISPATCH.value,
            "fallback": NodeNames.GENERATE_FALLBACK_RESPONSE.value,
            HandshakeSignals.PREFLIGHT_EXECUTED.value: NodeNames.SUTRAM_DISPATCH.value,

            # Air-lock / Hibernation routes
            HandshakeSignals.GATEWAY_IN_PROGRESS.value: NodeNames.END.value,
            HandshakeSignals.GATEWAY_PENDING.value: NodeNames.END.value,
            HandshakeSignals.GATEWAY_APPROVED.value: NodeNames.END.value,
            # Ignition / Execution trigger
            HandshakeSignals.GATEWAY_CLEARED.value: NodeNames.END.value,
            HandshakeSignals.WAITING_FOR_GATEWAY.value: NodeNames.END.value,

            # Brand new status
            "WAITING_FOR_COMPLETION": NodeNames.END.value,  # 👈 String alias mapping
            "WAITING_FOR_GATEWAY": NodeNames.END.value,
            HandshakeSignals.WAITING_FOR_COMPLETION.value: NodeNames.END.value,
            HandshakeSignals.GATEWAY_COMPLETED.value: NodeNames.PREFLIGHT_CHECK.value,

            "__end__": NodeNames.END.value,
            NodeNames.END.value: NodeNames.END.value,
        }
    ),
    NodeNames.NO_OP_NODE: NodeDefinition(
        name=NodeNames.NO_OP_NODE,
        orchestrator_method="no_op_node",
        routing_strategy=RoutingStrategy.TERMINAL,
        allowed_routes={"__end__": NodeNames.END.value}
    ),
    NodeNames.SUTRAM_DISPATCH: NodeDefinition(
        name=NodeNames.SUTRAM_DISPATCH,
        orchestrator_method="sutram_dispatch_node",
        routing_strategy=RoutingStrategy.CONDITIONAL_VALIDATION,
        allowed_routes={
            "continue": NodeNames.DISPATCH_VALIDATION.value,
            "fallback": NodeNames.GENERATE_FALLBACK_RESPONSE.value,
            "DISPATCH_EXECUTED": NodeNames.DISPATCH_VALIDATION.value,
            "__end__": NodeNames.END.value,
            NodeNames.END.value: NodeNames.END.value,
        }
    ),
    NodeNames.DISPATCH_VALIDATION: NodeDefinition(
        name=NodeNames.DISPATCH_VALIDATION,
        orchestrator_method="dispatch_validation_node",
        routing_strategy=RoutingStrategy.CONDITIONAL_VALIDATION,
        allowed_routes={
            "continue": NodeNames.TACTICAL_PLANNING.value,
            "fallback": NodeNames.GENERATE_FALLBACK_RESPONSE.value,
            "DISPATCH_VALIDATION": NodeNames.TACTICAL_PLANNING.value,
            "__end__": NodeNames.END.value,
            NodeNames.END.value: NodeNames.END.value,
        }
    ),
    NodeNames.TACTICAL_PLANNING: NodeDefinition(
        name=NodeNames.TACTICAL_PLANNING,
        orchestrator_method="tactical_planning_node",
        routing_strategy=RoutingStrategy.CONDITIONAL_VALIDATION,
        allowed_routes={
            "next": NodeNames.PLAN_VALIDATION.value,
            HandshakeSignals.GATEWAY_PENDING.value: NodeNames.PLAN_VALIDATION.value,
            "__end__": NodeNames.END.value,
            "wait": NodeNames.END.value,
            "hibernating": NodeNames.END.value,
        }
    ),
    NodeNames.PLAN_VALIDATION: NodeDefinition(
        name=NodeNames.PLAN_VALIDATION,
        orchestrator_method="plan_validation_node",
        routing_strategy=RoutingStrategy.CONDITIONAL_VALIDATION,
        is_interrupt_point=True,# ⏸️ Air-lock pause point
        allowed_routes={
            # Air-lock / Hibernation routes
            HandshakeSignals.GATEWAY_IN_PROGRESS.value: NodeNames.PLAN_VALIDATION.value,
            HandshakeSignals.GATEWAY_PENDING.value: NodeNames.END.value,
            # Ignition / Execution trigger
            HandshakeSignals.GATEWAY_CLEARED.value: NodeNames.EXECUTE_TEMPORAL_TOOL.value,
            HandshakeSignals.WAITING_FOR_GATEWAY.value: NodeNames.END.value,

            "rejected": NodeNames.PLAN_VALIDATION.value,
            "fallback": NodeNames.GENERATE_FALLBACK_RESPONSE.value,
            "__end__": NodeNames.END.value,
        }
    ),
    NodeNames.EXECUTE_TEMPORAL_TOOL: NodeDefinition(
        name=NodeNames.EXECUTE_TEMPORAL_TOOL,
        orchestrator_method="execute_temporal_tool",
        routing_strategy=RoutingStrategy.CONDITIONAL_CONTINUE,
        is_interrupt_point=True,
        allowed_routes={
            #HandshakeSignals.RUN_AGENT.value: NodeNames.RUN_AGENT,
            #HandshakeSignals.CONSOLIDATE_KNOWLEDGE.value: NodeNames.CONSOLIDATE_KNOWLEDGE,
            HandshakeSignals.NARASIMHA_AUDIT.value: NodeNames.NARASIMHA_AUDIT.value,
            HandshakeSignals.END.value: NodeNames.END.value,
            "wait": NodeNames.END.value,
            "hibernating": NodeNames.END.value,
            "__end__": NodeNames.END.value,
        }
    ),
    NodeNames.NARASIMHA_AUDIT: NodeDefinition(
        name=NodeNames.NARASIMHA_AUDIT,
        orchestrator_method="narasimha_audit_node",
        routing_strategy=RoutingStrategy.DIRECT,
        allowed_routes={
            "next": NodeNames.CONSOLIDATE_KNOWLEDGE.value,
            #HandshakeSignals.PLAN_VALIDATION.value: NodeNames.PLAN_VALIDATION,
            HandshakeSignals.CONSOLIDATE_KNOWLEDGE.value: NodeNames.CONSOLIDATE_KNOWLEDGE.value,
        },
    ),
    NodeNames.RUN_AGENT: NodeDefinition(
        name=NodeNames.RUN_AGENT,
        orchestrator_method="run_agent",
        routing_strategy=RoutingStrategy.DIRECT,
        allowed_routes={"next": NodeNames.CONSOLIDATE_KNOWLEDGE.value},
    ),
    NodeNames.CONSOLIDATE_KNOWLEDGE: NodeDefinition(
        name=NodeNames.CONSOLIDATE_KNOWLEDGE,
        orchestrator_method="consolidate_knowledge_node",
        routing_strategy=RoutingStrategy.DIRECT,
        allowed_routes={"next": NodeNames.MISSION_CRITIQUE.value},
    ),
    NodeNames.MISSION_CRITIQUE: NodeDefinition(
        name=NodeNames.MISSION_CRITIQUE,
        orchestrator_method="mission_critique_node",
        routing_strategy=RoutingStrategy.CONDITIONAL_CRITIQUE,
        allowed_routes={
            "re_dispatch": NodeNames.SUTRAM_DISPATCH.value,
            "end": NodeNames.END.value,
            "__end__": NodeNames.END.value,
        }
    ),
    NodeNames.GENERATE_FALLBACK_RESPONSE: NodeDefinition(
        name=NodeNames.GENERATE_FALLBACK_RESPONSE,
        orchestrator_method="generate_fallback_response",
        routing_strategy=RoutingStrategy.TERMINAL,
        allowed_routes={"__end__": NodeNames.END.value}
    )
}

def get_interrupt_nodes() -> List[str]:
    """Dynamically extracts all nodes marked as interrupt points (e.g., plan_validation)."""
    return [node.name.value for node in SOVEREIGN_NODE_REGISTRY.values() if node.is_interrupt_point]