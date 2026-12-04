from enum import StrEnum


class CouponQuoteKindType3Type1(StrEnum):
    BONUS = "bonus"
    FIXED = "fixed"
    PERCENT = "percent"

    def __str__(self) -> str:
        return str(self.value)
