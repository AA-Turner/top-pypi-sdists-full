from enum import StrEnum


class SiteLoginCheckStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    OFF = "off"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
