from enum import StrEnum


class AdsBidLadderRowReviewType0Outcome(StrEnum):
    BETTER = "better"
    SAME = "same"
    WORSE = "worse"

    def __str__(self) -> str:
        return str(self.value)
