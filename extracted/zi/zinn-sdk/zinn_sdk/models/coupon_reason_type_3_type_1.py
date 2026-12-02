from enum import StrEnum


class CouponReasonType3Type1(StrEnum):
    ALREADY_USED = "already_used"
    CURRENCY_MISMATCH = "currency_mismatch"
    EXHAUSTED = "exhausted"
    EXPIRED = "expired"
    INACTIVE = "inactive"
    NOT_ELIGIBLE = "not_eligible"
    NOT_FOUND = "not_found"
    NOT_STARTED = "not_started"

    def __str__(self) -> str:
        return str(self.value)
