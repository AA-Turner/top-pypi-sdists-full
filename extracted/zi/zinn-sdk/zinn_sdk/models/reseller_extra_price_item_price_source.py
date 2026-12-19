from enum import StrEnum


class ResellerExtraPriceItemPriceSource(StrEnum):
    LIST = "list"
    PRICE_LIST = "price_list"

    def __str__(self) -> str:
        return str(self.value)
