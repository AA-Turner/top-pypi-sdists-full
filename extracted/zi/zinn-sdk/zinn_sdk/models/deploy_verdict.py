from enum import StrEnum


class DeployVerdict(StrEnum):
    BROKEN = "broken"
    HEALTHY = "healthy"
    PENDING = "pending"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
