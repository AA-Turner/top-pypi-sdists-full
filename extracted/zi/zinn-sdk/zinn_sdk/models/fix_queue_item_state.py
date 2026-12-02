from enum import StrEnum


class FixQueueItemState(StrEnum):
    CLAIMED = "claimed"
    DUPLICATE = "duplicate"
    FIXED = "fixed"
    NEEDS_OWNER = "needs_owner"
    PROPOSED = "proposed"
    RECURRED = "recurred"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
