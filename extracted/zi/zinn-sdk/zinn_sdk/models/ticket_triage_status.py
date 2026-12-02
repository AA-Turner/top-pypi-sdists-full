from enum import StrEnum


class TicketTriageStatus(StrEnum):
    FAILED = "failed"
    PENDING = "pending"
    READY = "ready"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
