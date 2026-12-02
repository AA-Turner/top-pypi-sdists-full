from enum import StrEnum


class AdsCheckoutSourceProvider(StrEnum):
    FREEMIUS = "freemius"
    PADDLE = "paddle"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
