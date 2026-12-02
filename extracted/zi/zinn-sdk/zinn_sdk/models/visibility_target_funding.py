from enum import StrEnum


class VisibilityTargetFunding(StrEnum):
    CREDITS = "credits"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
