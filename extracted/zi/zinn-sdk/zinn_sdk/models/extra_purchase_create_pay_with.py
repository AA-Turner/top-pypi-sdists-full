from enum import StrEnum


class ExtraPurchaseCreatePayWith(StrEnum):
    CARD = "card"
    CREDIT = "credit"

    def __str__(self) -> str:
        return str(self.value)
