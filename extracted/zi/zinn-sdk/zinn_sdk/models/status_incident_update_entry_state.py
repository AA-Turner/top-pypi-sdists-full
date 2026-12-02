from enum import StrEnum


class StatusIncidentUpdateEntryState(StrEnum):
    CLOSED_UNVERIFIED = "closed_unverified"
    IDENTIFIED = "identified"
    INVESTIGATING = "investigating"
    MONITORING = "monitoring"
    RESOLVED = "resolved"

    def __str__(self) -> str:
        return str(self.value)
