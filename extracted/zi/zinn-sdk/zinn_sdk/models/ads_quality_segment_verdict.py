from enum import StrEnum


class AdsQualitySegmentVerdict(StrEnum):
    LEARNING = "learning"
    LOW = "low"
    NEVER = "never"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
