from enum import StrEnum


class ContainerAbuseStateState(StrEnum):
    CLEAR = "clear"
    CLEARED = "cleared"
    CONFIRMED = "confirmed"
    REVIEW = "review"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
