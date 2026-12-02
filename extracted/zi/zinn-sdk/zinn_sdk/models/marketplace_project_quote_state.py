from enum import StrEnum


class MarketplaceProjectQuoteState(StrEnum):
    ACCEPTED = "accepted"
    DECLINED = "declined"
    PAID = "paid"
    SUBMITTED = "submitted"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)
