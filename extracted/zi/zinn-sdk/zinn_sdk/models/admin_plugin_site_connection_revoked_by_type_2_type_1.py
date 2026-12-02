from enum import StrEnum


class AdminPluginSiteConnectionRevokedByType2Type1(StrEnum):
    SITE = "site"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
