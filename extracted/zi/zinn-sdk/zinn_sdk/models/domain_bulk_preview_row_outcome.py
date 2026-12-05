from enum import StrEnum


class DomainBulkPreviewRowOutcome(StrEnum):
    CANNOT = "cannot"
    CHANGE = "change"
    ELSEWHERE = "elsewhere"
    NO_CHANGE = "no_change"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
