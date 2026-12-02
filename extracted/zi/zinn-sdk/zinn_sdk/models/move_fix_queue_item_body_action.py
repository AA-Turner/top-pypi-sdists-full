from enum import StrEnum


class MoveFixQueueItemBodyAction(StrEnum):
    CLAIM = "claim"
    DUPLICATE = "duplicate"
    FIXED = "fixed"
    NEEDS_OWNER = "needs_owner"

    def __str__(self) -> str:
        return str(self.value)
