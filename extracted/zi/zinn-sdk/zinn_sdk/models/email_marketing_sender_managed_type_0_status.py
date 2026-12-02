from enum import StrEnum


class EmailMarketingSenderManagedType0Status(StrEnum):
    DEGRADED = "degraded"
    FAILED = "failed"
    PENDING = "pending"
    SUSPENDED = "suspended"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
