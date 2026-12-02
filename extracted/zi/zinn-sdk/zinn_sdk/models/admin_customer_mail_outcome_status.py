from enum import StrEnum


class AdminCustomerMailOutcomeStatus(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"
    FAILED = "failed"
    PENDING = "pending"
    SENT = "sent"
    SKIPPED = "skipped"
    SUPPRESSED = "suppressed"
    WITHHELD = "withheld"

    def __str__(self) -> str:
        return str(self.value)
