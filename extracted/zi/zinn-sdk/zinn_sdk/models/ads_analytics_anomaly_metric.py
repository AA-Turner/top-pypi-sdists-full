from enum import StrEnum


class AdsAnalyticsAnomalyMetric(StrEnum):
    CONVERSIONS_MILLI = "conversions_milli"
    COST_MICROS = "cost_micros"

    def __str__(self) -> str:
        return str(self.value)
