from enum import StrEnum


class OfferTone(StrEnum):
    INFO = "info"
    PROMO = "promo"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
