from enum import StrEnum


class SetAdminLiveChatHoursBodyMode(StrEnum):
    OFF = "off"
    ON = "on"
    SCHEDULED = "scheduled"

    def __str__(self) -> str:
        return str(self.value)
