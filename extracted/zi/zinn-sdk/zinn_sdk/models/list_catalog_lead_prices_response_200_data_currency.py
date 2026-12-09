from enum import StrEnum


class ListCatalogLeadPricesResponse200DataCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
