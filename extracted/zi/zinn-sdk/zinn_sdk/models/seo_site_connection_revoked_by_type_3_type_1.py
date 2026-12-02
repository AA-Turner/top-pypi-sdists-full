from enum import StrEnum


class SeoSiteConnectionRevokedByType3Type1(StrEnum):
    REPLACED = "replaced"
    SITE = "site"
    STAFF = "staff"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
