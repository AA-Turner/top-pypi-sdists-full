from enum import StrEnum


class SiteHealthScoreFactsItemKey(StrEnum):
    APP = "app"
    BACKUPS = "backups"
    ERRORS = "errors"
    SECURITY = "security"

    def __str__(self) -> str:
        return str(self.value)
