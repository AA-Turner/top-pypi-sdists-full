from enum import StrEnum


class AdminVerificationReviewResult(StrEnum):
    CLEAR = "clear"
    HIT = "hit"
    POSSIBLE_MATCH = "possible_match"

    def __str__(self) -> str:
        return str(self.value)
