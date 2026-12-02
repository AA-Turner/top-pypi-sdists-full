from enum import StrEnum


class SiteCustomDomainStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
