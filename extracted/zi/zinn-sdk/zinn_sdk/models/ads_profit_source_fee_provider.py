from enum import StrEnum


class AdsProfitSourceFeeProvider(StrEnum):
    FREEMIUS = "freemius"
    PADDLE = "paddle"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
