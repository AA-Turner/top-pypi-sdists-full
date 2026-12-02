from enum import StrEnum


class AdsPaidGeoThresholdsItemName(StrEnum):
    COUNTRY_SHARE_PCT = "country_share_pct"
    DEVICE_GAP_PCT = "device_gap_pct"
    DEVICE_STEP_PCT = "device_step_pct"
    MIN_SALES = "min_sales"
    WINDOW_DAYS = "window_days"

    def __str__(self) -> str:
        return str(self.value)
