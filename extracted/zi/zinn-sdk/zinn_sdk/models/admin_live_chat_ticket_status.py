from enum import StrEnum


class AdminLiveChatTicketStatus(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    PENDING = "pending"
    SOLVED = "solved"

    def __str__(self) -> str:
        return str(self.value)
