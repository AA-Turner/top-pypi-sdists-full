from enum import StrEnum


class SiteScheduledTaskSource(StrEnum):
    CRONTAB = "crontab"
    PANEL = "panel"

    def __str__(self) -> str:
        return str(self.value)
