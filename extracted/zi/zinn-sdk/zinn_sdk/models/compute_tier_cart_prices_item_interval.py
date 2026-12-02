from enum import StrEnum


class ComputeTierCartPricesItemInterval(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"

    def __str__(self) -> str:
        return str(self.value)
