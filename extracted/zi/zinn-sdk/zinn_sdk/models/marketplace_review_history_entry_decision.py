from enum import StrEnum


class MarketplaceReviewHistoryEntryDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    REJECT_AND_SUSPEND = "reject_and_suspend"
    REQUEST_CHANGES = "request_changes"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
