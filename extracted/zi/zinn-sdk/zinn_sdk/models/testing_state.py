from enum import StrEnum


class TestingState(StrEnum):
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    EXPIRED = "expired"
    NOT_MINE = "not_mine"
    OPENED = "opened"
    PAID = "paid"
    PARTLY_CREDITED = "partly_credited"
    REFUSED = "refused"
    REPORTS_READY = "reports_ready"
    SENT = "sent"
    TAKEN_OVER = "taken_over"
    TESTING = "testing"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)
