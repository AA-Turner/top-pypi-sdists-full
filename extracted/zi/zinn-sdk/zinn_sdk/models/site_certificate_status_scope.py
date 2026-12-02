from enum import StrEnum


class SiteCertificateStatusScope(StrEnum):
    SHARED = "shared"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
