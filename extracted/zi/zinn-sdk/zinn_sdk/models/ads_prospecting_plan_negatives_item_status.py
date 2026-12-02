from enum import StrEnum


class AdsProspectingPlanNegativesItemStatus(StrEnum):
    DROPPED = "dropped"
    KEPT = "kept"

    def __str__(self) -> str:
        return str(self.value)
