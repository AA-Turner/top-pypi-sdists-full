from enum import StrEnum


class AdminCdnSuspensionState(StrEnum):
    DISABLED = "disabled"
    REFUSED = "refused"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
