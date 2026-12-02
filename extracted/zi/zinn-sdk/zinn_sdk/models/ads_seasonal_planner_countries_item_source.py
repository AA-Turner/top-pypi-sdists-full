from enum import StrEnum


class AdsSeasonalPlannerCountriesItemSource(StrEnum):
    HISTORY = "history"
    NONE = "none"
    PLANNER = "planner"

    def __str__(self) -> str:
        return str(self.value)
