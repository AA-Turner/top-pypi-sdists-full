from enum import StrEnum


class AdminAgentProposalReversibility(StrEnum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    SELF_HEALING = "self_healing"

    def __str__(self) -> str:
        return str(self.value)
