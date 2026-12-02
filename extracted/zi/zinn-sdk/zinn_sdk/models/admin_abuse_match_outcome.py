from enum import StrEnum


class AdminAbuseMatchOutcome(StrEnum):
    FLAGGED = "flagged"
    LOCKED = "locked"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
