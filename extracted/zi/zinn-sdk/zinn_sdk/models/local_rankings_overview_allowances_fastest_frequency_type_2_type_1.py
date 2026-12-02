from enum import StrEnum


class LocalRankingsOverviewAllowancesFastestFrequencyType2Type1(StrEnum):
    DAILY = "daily"
    MONTHLY = "monthly"
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
