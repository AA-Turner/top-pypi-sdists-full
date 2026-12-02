from enum import StrEnum


class RivalPatchTier(StrEnum):
    FREE = "free"
    PREMIUM = "premium"

    def __str__(self) -> str:
        return str(self.value)
