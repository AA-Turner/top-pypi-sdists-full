from enum import StrEnum


class AdminNoticeState(StrEnum):
    ENDED = "ended"
    LIVE = "live"
    SCHEDULED = "scheduled"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)
