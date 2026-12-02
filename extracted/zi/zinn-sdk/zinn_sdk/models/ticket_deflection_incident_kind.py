from enum import StrEnum


class TicketDeflectionIncidentKind(StrEnum):
    INCIDENT = "incident"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
