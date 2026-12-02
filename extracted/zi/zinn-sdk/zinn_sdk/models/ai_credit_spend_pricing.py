from enum import StrEnum


class AiCreditSpendPricing(StrEnum):
    FIXED = "fixed"
    FREE = "free"
    METERED = "metered"

    def __str__(self) -> str:
        return str(self.value)
