from enum import StrEnum


class VisibilityTargetRequestFunding(StrEnum):
    CREDITS = "credits"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
