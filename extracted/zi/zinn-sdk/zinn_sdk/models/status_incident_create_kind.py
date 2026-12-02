from enum import StrEnum


class StatusIncidentCreateKind(StrEnum):
    INCIDENT = "incident"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
