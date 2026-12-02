from enum import StrEnum


class AdminVerificationSanctionsResult(StrEnum):
    CLEAR = "clear"
    HIT = "hit"
    NOT_SCREENED = "not_screened"
    POSSIBLE_MATCH = "possible_match"

    def __str__(self) -> str:
        return str(self.value)
