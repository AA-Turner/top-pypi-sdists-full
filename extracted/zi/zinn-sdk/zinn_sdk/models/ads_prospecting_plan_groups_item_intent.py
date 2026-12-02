from enum import StrEnum


class AdsProspectingPlanGroupsItemIntent(StrEnum):
    ALTERNATIVE = "alternative"
    BRAND = "brand"
    CATEGORY = "category"
    PROBLEM = "problem"

    def __str__(self) -> str:
        return str(self.value)
