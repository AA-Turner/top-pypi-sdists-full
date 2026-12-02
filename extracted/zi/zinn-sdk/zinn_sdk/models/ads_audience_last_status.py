from enum import StrEnum


class AdsAudienceLastStatus(StrEnum):
    FAILED = "failed"
    NEVER = "never"
    PROCESSING = "processing"
    REFUSED = "refused"
    SYNCED = "synced"

    def __str__(self) -> str:
        return str(self.value)
