from enum import StrEnum


class CouponQuoteItemKind(StrEnum):
    EXTRA = "extra"
    HOSTING_PLAN = "hosting_plan"

    def __str__(self) -> str:
        return str(self.value)
