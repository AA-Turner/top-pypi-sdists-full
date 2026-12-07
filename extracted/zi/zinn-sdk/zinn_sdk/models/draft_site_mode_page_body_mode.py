from enum import StrEnum


class DraftSiteModePageBodyMode(StrEnum):
    COMING_SOON = "coming_soon"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
