from enum import StrEnum


class AdminPanelLicenceState(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING = "pending"
    RELEASED = "released"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
