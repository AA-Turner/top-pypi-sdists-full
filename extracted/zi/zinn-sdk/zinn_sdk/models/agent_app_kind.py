from enum import StrEnum


class AgentAppKind(StrEnum):
    AGENT = "agent"
    ENVIRONMENT = "environment"

    def __str__(self) -> str:
        return str(self.value)
