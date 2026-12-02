from enum import StrEnum


class ExtraPurchaseCreateSettle(StrEnum):
    CHARGE = "charge"
    CHECKOUT = "checkout"

    def __str__(self) -> str:
        return str(self.value)
