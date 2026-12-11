from enum import StrEnum


class ResellerProgramStatus(StrEnum):
    ACTIVE = "active"
    PENDING = "pending"
    REFUSED = "refused"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
