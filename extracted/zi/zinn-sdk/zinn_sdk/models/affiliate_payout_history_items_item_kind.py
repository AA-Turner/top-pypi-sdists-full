from enum import StrEnum


class AffiliatePayoutHistoryItemsItemKind(StrEnum):
    CASH = "cash"
    CREDIT = "credit"

    def __str__(self) -> str:
        return str(self.value)
