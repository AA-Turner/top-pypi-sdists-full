from enum import StrEnum


class AdsAnalyticsForecastCeilingSource(StrEnum):
    ACCOUNTS = "accounts"
    CROSS = "cross"
    MIXED = "mixed"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
