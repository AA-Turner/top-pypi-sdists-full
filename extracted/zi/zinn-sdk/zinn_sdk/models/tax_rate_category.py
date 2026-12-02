from enum import StrEnum


class TaxRateCategory(StrEnum):
    REDUCED = "reduced"
    STANDARD = "standard"
    ZERO = "zero"

    def __str__(self) -> str:
        return str(self.value)
