from enum import StrEnum


class CheckSitePublicKind(StrEnum):
    CACHE = "cache"
    PHP = "php"
    REDIRECT = "redirect"

    def __str__(self) -> str:
        return str(self.value)
