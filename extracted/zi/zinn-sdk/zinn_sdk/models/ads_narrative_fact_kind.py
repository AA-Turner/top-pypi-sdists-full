from enum import StrEnum


class AdsNarrativeFactKind(StrEnum):
    ANOMALY = "anomaly"
    CAMPAIGN = "campaign"
    CHANGES = "changes"
    FORECAST = "forecast"
    PERIOD = "period"
    TOTAL = "total"

    def __str__(self) -> str:
        return str(self.value)
