from enum import StrEnum


class SyndicationChannelTier(StrEnum):
    BYO = "byo"
    OPEN = "open"
    REVIEW = "review"

    def __str__(self) -> str:
        return str(self.value)
