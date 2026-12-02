from enum import StrEnum


class AdsQualitySegmentsThresholdsItemName(StrEnum):
    BID_DOWN_PCT = "bid_down_pct"
    CUT_RATIO_PCT = "cut_ratio_pct"
    MIN_SIGNUPS = "min_signups"
    WINDOW_DAYS = "window_days"

    def __str__(self) -> str:
        return str(self.value)
