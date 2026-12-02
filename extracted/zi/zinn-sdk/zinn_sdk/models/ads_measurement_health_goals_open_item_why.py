from enum import StrEnum


class AdsMeasurementHealthGoalsOpenItemWhy(StrEnum):
    GOAL_MISSING = "goal_missing"
    SUGGEST_GOAL_NO_PRIMARY = "suggest_goal_no_primary"

    def __str__(self) -> str:
        return str(self.value)
