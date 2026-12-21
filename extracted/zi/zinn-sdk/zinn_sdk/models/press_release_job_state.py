from enum import StrEnum


class PressReleaseJobState(StrEnum):
    APPROVED = "approved"
    AWAITING_BRIEF = "awaiting_brief"
    DELIVERED = "delivered"
    HELD = "held"
    REVIEW = "review"
    SUBMITTED = "submitted"
    WRITING = "writing"

    def __str__(self) -> str:
        return str(self.value)
