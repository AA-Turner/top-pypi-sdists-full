from enum import StrEnum


class SiteTranslationMeasureStatus(StrEnum):
    FAILED = "failed"
    PENDING = "pending"
    READY = "ready"
    TOO_LARGE = "too_large"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
