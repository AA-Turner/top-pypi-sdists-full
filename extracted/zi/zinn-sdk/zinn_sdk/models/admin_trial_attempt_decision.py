from enum import StrEnum


class AdminTrialAttemptDecision(StrEnum):
    BLOCKED = "blocked"
    FLAGGED = "flagged"

    def __str__(self) -> str:
        return str(self.value)
