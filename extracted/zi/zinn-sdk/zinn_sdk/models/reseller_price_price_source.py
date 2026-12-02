from enum import StrEnum


class ResellerPricePriceSource(StrEnum):
    MARKUP = "markup"
    PRICE_LIST = "price_list"
    UNPRICED = "unpriced"

    def __str__(self) -> str:
        return str(self.value)
