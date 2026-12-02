from enum import StrEnum


class StoreSupportTicketStatus(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    PENDING = "pending"
    SOLVED = "solved"

    def __str__(self) -> str:
        return str(self.value)
