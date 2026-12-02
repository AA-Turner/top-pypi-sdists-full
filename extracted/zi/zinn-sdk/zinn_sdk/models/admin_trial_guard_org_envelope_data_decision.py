from enum import StrEnum


class AdminTrialGuardOrgEnvelopeDataDecision(StrEnum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    DISABLED = "disabled"
    FLAGGED = "flagged"

    def __str__(self) -> str:
        return str(self.value)
