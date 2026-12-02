from enum import StrEnum


class MarketplaceOrderDisputeRefusalCodeType3Type1(StrEnum):
    ALREADY_DISPUTED = "ALREADY_DISPUTED"
    NOT_DISPUTABLE = "NOT_DISPUTABLE"
    NOT_YET_DISPUTABLE = "NOT_YET_DISPUTABLE"

    def __str__(self) -> str:
        return str(self.value)
