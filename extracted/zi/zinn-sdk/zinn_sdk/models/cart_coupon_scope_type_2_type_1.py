from enum import StrEnum


class CartCouponScopeType2Type1(StrEnum):
    FIRST_PERIOD = "first_period"

    def __str__(self) -> str:
        return str(self.value)
