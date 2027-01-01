from enum import StrEnum

class ForgeNotificationsForgejo(StrEnum):
    OFF = "off"
    ON = "on"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
