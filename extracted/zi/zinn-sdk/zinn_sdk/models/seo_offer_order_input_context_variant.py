from enum import StrEnum


class SeoOfferOrderInputContextVariant(StrEnum):
    A = "a"
    B = "b"

    def __str__(self) -> str:
        return str(self.value)
