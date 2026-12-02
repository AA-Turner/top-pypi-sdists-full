from enum import StrEnum


class ListResellerSupportTicketsStatus(StrEnum):
    ACTIVE = "active"
    CLOSED = "closed"
    OPEN = "open"
    PENDING = "pending"
    SOLVED = "solved"

    def __str__(self) -> str:
        return str(self.value)
