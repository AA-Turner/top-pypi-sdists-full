from enum import StrEnum


class MarketplacePayoutScheduleInstantType0ReasonsItem(StrEnum):
    RECENT_CHARGEBACK = "recent_chargeback"
    RECENT_DISPUTE = "recent_dispute"
    RECENT_REFUND = "recent_refund"
    SWITCHED_OFF = "switched_off"
    TOO_FEW_ORDERS = "too_few_orders"

    def __str__(self) -> str:
        return str(self.value)
