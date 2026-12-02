from enum import StrEnum


class HtaccessCaseState(StrEnum):
    DISMISSED = "dismissed"
    FIXED = "fixed"
    LIFTED = "lifted"
    NOTIFIED = "notified"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
