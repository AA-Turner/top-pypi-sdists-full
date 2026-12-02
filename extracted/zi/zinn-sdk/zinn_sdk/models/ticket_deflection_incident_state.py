from enum import StrEnum


class TicketDeflectionIncidentState(StrEnum):
    CLOSED_UNVERIFIED = "closed_unverified"
    IDENTIFIED = "identified"
    INVESTIGATING = "investigating"
    MONITORING = "monitoring"
    RESOLVED = "resolved"
    SCHEDULED = "scheduled"

    def __str__(self) -> str:
        return str(self.value)
