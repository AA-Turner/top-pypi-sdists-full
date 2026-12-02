from enum import StrEnum


class CouponQuoteScopeType3Type1(StrEnum):
    FIRST_PERIOD = "first_period"

    def __str__(self) -> str:
        return str(self.value)
