from enum import StrEnum


class MarketplaceMessageReportReceiptState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
