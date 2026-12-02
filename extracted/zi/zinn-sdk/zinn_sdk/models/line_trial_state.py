from enum import StrEnum


class LineTrialState(StrEnum):
    ACTIVE = "active"
    AVAILABLE = "available"
    SUBSCRIBED = "subscribed"
    USED = "used"

    def __str__(self) -> str:
        return str(self.value)
