from enum import StrEnum


class AdsSmartBidHealthItemState(StrEnum):
    FAILING = "failing"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
