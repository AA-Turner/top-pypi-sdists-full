from enum import StrEnum


class AdsPlacementGoalSource(StrEnum):
    GOAL = "goal"
    OBJECTIVE = "objective"

    def __str__(self) -> str:
        return str(self.value)
