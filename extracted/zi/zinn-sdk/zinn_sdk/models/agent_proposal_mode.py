from enum import StrEnum


class AgentProposalMode(StrEnum):
    ATTENDED = "attended"
    CANARY = "canary"
    FLEET = "fleet"

    def __str__(self) -> str:
        return str(self.value)
