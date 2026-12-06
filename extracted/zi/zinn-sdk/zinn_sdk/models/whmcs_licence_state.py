from enum import StrEnum


class WhmcsLicenceState(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
