from enum import StrEnum


class AdsReviewSpecOptionsItem(StrEnum):
    EXTEND = "extend"
    KEEP = "keep"
    PAUSE = "pause"
    REVERT = "revert"

    def __str__(self) -> str:
        return str(self.value)
