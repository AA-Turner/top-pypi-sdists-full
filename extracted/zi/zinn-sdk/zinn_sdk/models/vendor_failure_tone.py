from enum import StrEnum


class VendorFailureTone(StrEnum):
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
