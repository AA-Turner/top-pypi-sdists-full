from enum import StrEnum


class WordPressFleetSiteSiteModeType0Mode(StrEnum):
    COMING_SOON = "coming_soon"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
