from enum import StrEnum


class AddAdsCheckoutSourceBodyProvider(StrEnum):
    FREEMIUS = "freemius"
    PADDLE = "paddle"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
