from enum import StrEnum


class AdsSmartBidHealthItemStatus(StrEnum):
    GAP = "gap"
    NOT_CHECKED = "not_checked"
    UNREADABLE = "unreadable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
