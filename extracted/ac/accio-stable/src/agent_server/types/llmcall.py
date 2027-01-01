"""Agent Server's vendor-independent LLM request attribution contract.

Harnesses interpret native signals and emit these headers. Model Proxy transports
opaque header mappings and neither imports nor interprets this contract.
"""

from dataclasses import dataclass
from enum import Enum


class LLMRequestType(str, Enum):
    AGENT_LOOP = "agent_loop"
    COMPACTION = "compaction"
    AUXILIARY = "auxiliary"
    UNKNOWN = "unknown"


class LLMAgentRole(str, Enum):
    MAIN = "main"
    SUBAGENT = "subagent"
    WORKFLOW = "workflow"
    UNKNOWN = "unknown"


class LLMCompactionTrigger(str, Enum):
    AUTO = "auto"
    MANUAL = "manual"
    REACTIVE = "reactive"


REQUEST_TYPE_HEADER = "x-request-type"
AGENT_ROLE_HEADER = "x-agent-role"
AGENT_ID_HEADER = "x-agent-id"
PARENT_AGENT_ID_HEADER = "x-parent-agent-id"
AGENT_TYPE_HEADER = "x-agent-type"
COMPACTION_TRIGGER_HEADER = "x-compaction-trigger"
CONTEXT_COMPACTED_HEADER = "x-context-compacted"


@dataclass(frozen=True)
class LLMCallAttribution:
    request_type: LLMRequestType = LLMRequestType.UNKNOWN
    agent_role: LLMAgentRole = LLMAgentRole.UNKNOWN
    agent_id: str | None = None
    parent_agent_id: str | None = None
    agent_type: str | None = None
    compaction_trigger: LLMCompactionTrigger | None = None
    context_compacted: LLMCompactionTrigger | None = None

    def headers(self) -> dict[str, str]:
        """Serialize attribution without replacing platform Session or Turn identity."""
        result = {REQUEST_TYPE_HEADER: self.request_type.value, AGENT_ROLE_HEADER: self.agent_role.value}
        for name, value in (
            (AGENT_ID_HEADER, self.agent_id),
            (PARENT_AGENT_ID_HEADER, self.parent_agent_id),
            (AGENT_TYPE_HEADER, self.agent_type),
            (COMPACTION_TRIGGER_HEADER, self.compaction_trigger),
            (CONTEXT_COMPACTED_HEADER, self.context_compacted),
        ):
            if value:
                result[name] = value.value if isinstance(value, Enum) else value
        return result
