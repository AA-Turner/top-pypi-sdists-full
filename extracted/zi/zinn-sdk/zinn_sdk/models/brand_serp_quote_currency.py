from enum import StrEnum


class BrandSerpQuoteCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
