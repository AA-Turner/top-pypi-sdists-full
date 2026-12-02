from enum import StrEnum


class SeoProductRunCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
