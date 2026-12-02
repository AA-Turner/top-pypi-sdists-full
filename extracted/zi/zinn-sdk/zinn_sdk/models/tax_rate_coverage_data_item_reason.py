from enum import StrEnum


class TaxRateCoverageDataItemReason(StrEnum):
    EXPIRED_OR_FUTURE = "expired_or_future"
    NO_RATE_ROW = "no_rate_row"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
