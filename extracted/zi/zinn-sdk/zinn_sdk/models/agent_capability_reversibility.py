from enum import StrEnum


class AgentCapabilityReversibility(StrEnum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    SELF_HEALING = "self_healing"

    def __str__(self) -> str:
        return str(self.value)
