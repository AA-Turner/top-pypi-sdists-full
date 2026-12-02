from enum import StrEnum


class SeoAccountCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
