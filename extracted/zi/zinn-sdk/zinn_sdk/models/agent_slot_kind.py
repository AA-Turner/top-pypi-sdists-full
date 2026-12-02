from enum import StrEnum


class AgentSlotKind(StrEnum):
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
