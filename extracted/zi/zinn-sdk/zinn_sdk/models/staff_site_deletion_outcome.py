from enum import StrEnum


class StaffSiteDeletionOutcome(StrEnum):
    REARMED = "rearmed"
    REQUESTED = "requested"

    def __str__(self) -> str:
        return str(self.value)
