from enum import StrEnum


class AgedDomainOrderHoldReason(StrEnum):
    FULFILMENT_HOLD = "fulfilment_hold"
    OWNER_DETAILS_NEEDED = "owner_details_needed"
    SOLD_AFTER_PAYMENT = "sold_after_payment"
    TRANSFER_FAILED = "transfer_failed"

    def __str__(self) -> str:
        return str(self.value)
