from enum import StrEnum


class SiteServiceRestartOutcomeService(StrEnum):
    CACHE = "cache"
    DATABASE = "database"
    MAIL = "mail"
    PHP = "php"
    WEB = "web"

    def __str__(self) -> str:
        return str(self.value)
