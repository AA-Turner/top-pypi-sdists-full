from enum import StrEnum


class ReportScheduleCreateCadence(StrEnum):
    MONTHLY = "monthly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
