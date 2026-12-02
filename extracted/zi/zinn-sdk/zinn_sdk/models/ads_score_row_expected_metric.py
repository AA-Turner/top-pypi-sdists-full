from enum import StrEnum


class AdsScoreRowExpectedMetric(StrEnum):
    COST_PER_OUTCOME = "cost_per_outcome"
    OUTCOMES = "outcomes"

    def __str__(self) -> str:
        return str(self.value)
