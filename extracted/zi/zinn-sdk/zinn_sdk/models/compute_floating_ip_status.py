from enum import StrEnum


class ComputeFloatingIpStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING = "pending"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
