from enum import StrEnum


class AdsAnalyticsForecastState(StrEnum):
    AT_CEILING = "at_ceiling"
    AT_RISK = "at_risk"
    NO_CEILING = "no_ceiling"
    NO_SPEND = "no_spend"
    OVER = "over"
    UNDER = "under"

    def __str__(self) -> str:
        return str(self.value)
