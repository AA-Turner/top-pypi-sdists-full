from enum import StrEnum


class SiteSubdomainStatus(StrEnum):
    ACTIVE = "active"
    DELETING = "deleting"
    FAILED = "failed"
    PENDING = "pending"
    VALUE_4 = ""

    def __str__(self) -> str:
        return str(self.value)
