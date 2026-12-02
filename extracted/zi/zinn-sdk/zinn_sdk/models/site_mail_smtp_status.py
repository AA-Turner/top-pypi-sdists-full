from enum import StrEnum


class SiteMailSmtpStatus(StrEnum):
    ACTIVE = "active"
    FAILING = "failing"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
