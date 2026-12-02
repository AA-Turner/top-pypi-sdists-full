from enum import StrEnum


class SiteServiceScope(StrEnum):
    ACCOUNT = "account"
    HOST = "host"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
