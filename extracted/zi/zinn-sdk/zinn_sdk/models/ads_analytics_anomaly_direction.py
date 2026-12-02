from enum import StrEnum


class AdsAnalyticsAnomalyDirection(StrEnum):
    DOWN = "down"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)
