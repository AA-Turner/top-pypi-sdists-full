from enum import StrEnum


class AdminPayoutMethodReviewAction(StrEnum):
    NOTIFIED = "notified"
    REJECT = "reject"
    VERIFY = "verify"

    def __str__(self) -> str:
        return str(self.value)
