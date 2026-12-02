from enum import StrEnum


class AdsAnalyticsNarrativeStatus(StrEnum):
    EMPTY = "empty"
    FAILED = "failed"
    REFUSED = "refused"
    WITHHELD = "withheld"
    WRITING = "writing"
    WRITTEN = "written"

    def __str__(self) -> str:
        return str(self.value)
