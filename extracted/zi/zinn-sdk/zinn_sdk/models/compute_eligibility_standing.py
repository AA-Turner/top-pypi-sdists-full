from enum import StrEnum


class ComputeEligibilityStanding(StrEnum):
    CUSTOM = "custom"
    ESTABLISHED = "established"
    NEW = "new"

    def __str__(self) -> str:
        return str(self.value)
