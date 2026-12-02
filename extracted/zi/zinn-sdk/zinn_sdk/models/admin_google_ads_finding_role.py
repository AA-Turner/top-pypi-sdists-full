from enum import StrEnum


class AdminGoogleAdsFindingRole(StrEnum):
    AUTOPILOT = "autopilot"
    INFO = "info"
    NEEDS_YOU = "needs_you"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)
