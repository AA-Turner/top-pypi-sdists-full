from enum import StrEnum


class ListAdminTicketsStatus(StrEnum):
    ACTIVE = "active"
    CLOSED = "closed"
    OPEN = "open"
    PENDING = "pending"
    SOLVED = "solved"

    def __str__(self) -> str:
        return str(self.value)
