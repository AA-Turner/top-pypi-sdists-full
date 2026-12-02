from enum import StrEnum


class AdminCustomerMailOutcomeOutcome(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"
    DELIVERED = "delivered"
    FAILED = "failed"
    PENDING = "pending"
    SENT = "sent"
    SKIPPED = "skipped"
    SUPPRESSED = "suppressed"
    WITHHELD = "withheld"

    def __str__(self) -> str:
        return str(self.value)
