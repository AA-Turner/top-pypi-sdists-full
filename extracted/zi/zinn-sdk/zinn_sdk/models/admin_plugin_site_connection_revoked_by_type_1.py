from enum import StrEnum


class AdminPluginSiteConnectionRevokedByType1(StrEnum):
    SITE = "site"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
