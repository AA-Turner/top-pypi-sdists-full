from enum import StrEnum


class ListResellerClientsStatus(StrEnum):
    ACTIVE = "active"
    ALL = "all"
    CLOSED = "closed"
    OPEN = "open"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
