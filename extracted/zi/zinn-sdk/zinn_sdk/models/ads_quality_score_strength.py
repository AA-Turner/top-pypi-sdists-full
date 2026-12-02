from enum import StrEnum


class AdsQualityScoreStrength(StrEnum):
    AVERAGE = "AVERAGE"
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    POOR = "POOR"

    def __str__(self) -> str:
        return str(self.value)
