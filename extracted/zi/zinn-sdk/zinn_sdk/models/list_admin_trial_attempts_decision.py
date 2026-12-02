from enum import StrEnum


class ListAdminTrialAttemptsDecision(StrEnum):
    BLOCKED = "blocked"
    FLAGGED = "flagged"

    def __str__(self) -> str:
        return str(self.value)
