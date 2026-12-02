from enum import StrEnum


class SiteSeoSettingsUpdateCadence(StrEnum):
    DAILY = "daily"
    EVERY_OTHER_DAY = "every_other_day"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
