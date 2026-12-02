from enum import StrEnum


class TimeRateCreateKind(StrEnum):
    FIXED = "fixed"
    HOURLY = "hourly"

    def __str__(self) -> str:
        return str(self.value)
