from enum import StrEnum


class AdminTicketStatus(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    PENDING = "pending"
    SOLVED = "solved"

    def __str__(self) -> str:
        return str(self.value)
