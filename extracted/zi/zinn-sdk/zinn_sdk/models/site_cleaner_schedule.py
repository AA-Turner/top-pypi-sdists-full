from enum import StrEnum


class SiteCleanerSchedule(StrEnum):
    DAILY = "daily"
    MONTHLY = "monthly"
    OFF = "off"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
