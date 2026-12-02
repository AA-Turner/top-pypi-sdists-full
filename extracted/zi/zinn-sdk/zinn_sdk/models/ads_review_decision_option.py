from enum import StrEnum


class AdsReviewDecisionOption(StrEnum):
    EXTEND = "extend"
    EXTEND30 = "extend30"
    EXTEND60 = "extend60"
    EXTEND90 = "extend90"
    KEEP = "keep"
    PAUSE = "pause"
    REVERT = "revert"

    def __str__(self) -> str:
        return str(self.value)
