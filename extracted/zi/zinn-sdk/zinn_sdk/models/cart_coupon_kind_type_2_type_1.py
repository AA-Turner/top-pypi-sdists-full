from enum import StrEnum


class CartCouponKindType2Type1(StrEnum):
    FIXED = "fixed"
    PERCENT = "percent"

    def __str__(self) -> str:
        return str(self.value)
