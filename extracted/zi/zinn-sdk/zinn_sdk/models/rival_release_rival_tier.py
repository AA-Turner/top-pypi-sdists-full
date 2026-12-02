from enum import StrEnum


class RivalReleaseRivalTier(StrEnum):
    FREE = "free"
    PREMIUM = "premium"

    def __str__(self) -> str:
        return str(self.value)
