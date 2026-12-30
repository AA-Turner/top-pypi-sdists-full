from enum import StrEnum


class SiteMakerPublishWishStatus(StrEnum):
    CANCELLED = "cancelled"
    DONE = "done"
    FAILED = "failed"
    PUBLISHING = "publishing"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
