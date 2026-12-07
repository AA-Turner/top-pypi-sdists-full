from enum import StrEnum


class SiteSiteModeType0Mode(StrEnum):
    COMING_SOON = "coming_soon"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
