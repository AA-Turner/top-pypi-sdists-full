from enum import StrEnum


class LeadsSearchResultCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
