from enum import StrEnum


class AdsSeasonalPlannerPlansItemSource(StrEnum):
    HISTORY = "history"
    NONE = "none"
    PLANNER = "planner"

    def __str__(self) -> str:
        return str(self.value)
