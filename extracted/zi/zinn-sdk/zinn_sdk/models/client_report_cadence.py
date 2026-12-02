from enum import StrEnum


class ClientReportCadence(StrEnum):
    MANUAL = "manual"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
