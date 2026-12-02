from enum import StrEnum


class IncidentState(StrEnum):
    ACTING = "acting"
    OPEN = "open"
    PAGED = "paged"
    RESOLVED = "resolved"

    def __str__(self) -> str:
        return str(self.value)
