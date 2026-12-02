from enum import StrEnum


class RevenueAnalyticsCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
