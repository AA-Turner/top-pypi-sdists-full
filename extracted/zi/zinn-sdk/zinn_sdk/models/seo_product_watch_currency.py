from enum import StrEnum


class SeoProductWatchCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
