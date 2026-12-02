from enum import StrEnum


class AgentSlotAppKind(StrEnum):
    AGENT = "agent"
    ENVIRONMENT = "environment"

    def __str__(self) -> str:
        return str(self.value)
