from enum import StrEnum


class SocialReportSchedulePatchCadence(StrEnum):
    MONTHLY = "monthly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
