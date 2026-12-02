from enum import StrEnum


class AdminCouponScope(StrEnum):
    FIRST_PERIOD = "first_period"

    def __str__(self) -> str:
        return str(self.value)
