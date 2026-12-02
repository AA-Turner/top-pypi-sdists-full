from enum import StrEnum


class AdsProfitValueBasis(StrEnum):
    PROFIT = "profit"
    REVENUE = "revenue"

    def __str__(self) -> str:
        return str(self.value)
