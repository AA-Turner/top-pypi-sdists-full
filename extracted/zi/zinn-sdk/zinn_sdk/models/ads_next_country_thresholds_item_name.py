from enum import StrEnum


class AdsNextCountryThresholdsItemName(StrEnum):
    MIN_SALES = "min_sales"
    MIN_SIGNUPS = "min_signups"
    WINDOW_DAYS = "window_days"

    def __str__(self) -> str:
        return str(self.value)
