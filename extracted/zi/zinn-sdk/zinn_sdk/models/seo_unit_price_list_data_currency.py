from enum import StrEnum


class SeoUnitPriceListDataCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
