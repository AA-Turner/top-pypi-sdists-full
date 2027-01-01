from enum import StrEnum

class MissedScheduledRunState(StrEnum):
    ACTIVE = "active"
    DISABLEDFORK = "disabledFork"
    DISABLEDINACTIVITY = "disabledInactivity"
    DISABLEDMANUALLY = "disabledManually"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
