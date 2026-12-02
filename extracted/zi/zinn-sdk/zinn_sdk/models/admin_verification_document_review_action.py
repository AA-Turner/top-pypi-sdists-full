from enum import StrEnum


class AdminVerificationDocumentReviewAction(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"

    def __str__(self) -> str:
        return str(self.value)
