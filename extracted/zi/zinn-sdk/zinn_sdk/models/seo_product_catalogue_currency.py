from enum import StrEnum


class SeoProductCatalogueCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
