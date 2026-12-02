from enum import StrEnum


class CrashedSiteServiceScope(StrEnum):
    ACCOUNT = "account"
    HOST = "host"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
