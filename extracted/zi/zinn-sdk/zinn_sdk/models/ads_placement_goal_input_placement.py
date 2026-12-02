from enum import StrEnum


class AdsPlacementGoalInputPlacement(StrEnum):
    ABSOLUTE_TOP = "absolute_top"
    TOP = "top"

    def __str__(self) -> str:
        return str(self.value)
