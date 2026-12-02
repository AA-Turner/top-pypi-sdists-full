from enum import StrEnum


class AdminVerificationReviewAction(StrEnum):
    APPROVE = "approve"
    BEGIN = "begin"
    REJECT = "reject"
    SCREEN = "screen"

    def __str__(self) -> str:
        return str(self.value)
