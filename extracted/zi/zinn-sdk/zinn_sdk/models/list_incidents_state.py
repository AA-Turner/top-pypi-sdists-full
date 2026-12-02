from enum import StrEnum


class ListIncidentsState(StrEnum):
    ACTING = "acting"
    ACTIVE = "active"
    ALL = "all"
    OPEN = "open"
    PAGED = "paged"
    RESOLVED = "resolved"

    def __str__(self) -> str:
        return str(self.value)
