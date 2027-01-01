from enum import StrEnum

class ServerEventKind(StrEnum):
    AUTH = "auth"
    AUTOMATION = "automation"
    DEGRADED = "degraded"
    FORGE_CALL = "forge_call"
    MCP_CALL = "mcp_call"
    REQUEST = "request"
    SCHEDULED_MERGE = "scheduled_merge"
    STREAM = "stream"
    SYSTEM = "system"
    WEBHOOK = "webhook"

    def __str__(self) -> str:
        return str(self.value)
