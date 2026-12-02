from enum import StrEnum


class AdminStaffQueueKey(StrEnum):
    LISTING_REVIEW = "listing-review"
    PAYOUT_METHOD_REVIEW = "payout-method-review"
    SELLER_VERIFICATION = "seller-verification"

    def __str__(self) -> str:
        return str(self.value)
