from enum import StrEnum


class ListDeploysVerdict(StrEnum):
    ATTENTION = "attention"
    BROKEN = "broken"
    HEALTHY = "healthy"
    PENDING = "pending"
    UNSETTLED = "unsettled"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
