from enum import StrEnum


class MailRoutingStatus(StrEnum):
    CONVERGED = "converged"
    FAILED = "failed"
    HELD = "held"
    PENDING = "pending"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
