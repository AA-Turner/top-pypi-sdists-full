from enum import StrEnum


class AgencyBoardAiSettingsDigestCadence(StrEnum):
    DAILY = "daily"
    OFF = "off"
    WEEKDAYS = "weekdays"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
