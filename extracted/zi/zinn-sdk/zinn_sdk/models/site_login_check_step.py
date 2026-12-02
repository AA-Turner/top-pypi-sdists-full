from enum import StrEnum


class SiteLoginCheckStep(StrEnum):
    IDLE = "idle"
    QUEUED = "queued"
    SITE = "site"
    WIDGET = "widget"

    def __str__(self) -> str:
        return str(self.value)
