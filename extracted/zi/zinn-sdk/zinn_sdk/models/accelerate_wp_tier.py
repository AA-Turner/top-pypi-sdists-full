from enum import StrEnum


class AccelerateWpTier(StrEnum):
    FREE = "free"
    PREMIUM = "premium"

    def __str__(self) -> str:
        return str(self.value)
