from enum import StrEnum


class SiteMakerPluginPlanRefusalType0Kind(StrEnum):
    OUT_OF_CREDIT = "out_of_credit"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
