from enum import StrEnum


class AdsProspectingPlanNegativesItemClass(StrEnum):
    FREE_SEEKER = "free_seeker"
    STARTER = "starter"

    def __str__(self) -> str:
        return str(self.value)
