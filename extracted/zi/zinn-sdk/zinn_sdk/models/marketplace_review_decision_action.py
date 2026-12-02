from enum import StrEnum


class MarketplaceReviewDecisionAction(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    REJECT_AND_SUSPEND = "reject_and_suspend"
    REQUEST_CHANGES = "request_changes"
    TAKE_DOWN = "take_down"

    def __str__(self) -> str:
        return str(self.value)
