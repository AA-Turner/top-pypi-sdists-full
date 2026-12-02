from enum import StrEnum


class AgentProposalState(StrEnum):
    APPLIED = "applied"
    APPLYING = "applying"
    APPROVED = "approved"
    FAILED = "failed"
    PROPOSED = "proposed"
    REJECTED = "rejected"
    REVERTED = "reverted"

    def __str__(self) -> str:
        return str(self.value)
