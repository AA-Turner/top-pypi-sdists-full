from enum import StrEnum


class SeoSiteConnectionRevokedByType2Type1(StrEnum):
    REPLACED = "replaced"
    SITE = "site"
    STAFF = "staff"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
