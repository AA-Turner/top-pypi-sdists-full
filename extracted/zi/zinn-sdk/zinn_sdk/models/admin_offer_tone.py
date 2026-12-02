from enum import StrEnum


class AdminOfferTone(StrEnum):
    INFO = "info"
    PROMO = "promo"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
