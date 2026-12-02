from enum import StrEnum


class SiteServiceRestartRequestService(StrEnum):
    CACHE = "cache"
    DATABASE = "database"
    MAIL = "mail"
    PHP = "php"
    WEB = "web"

    def __str__(self) -> str:
        return str(self.value)
