from enum import StrEnum


class SetSiteModeRequestMode(StrEnum):
    COMING_SOON = "coming_soon"
    LIVE = "live"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
