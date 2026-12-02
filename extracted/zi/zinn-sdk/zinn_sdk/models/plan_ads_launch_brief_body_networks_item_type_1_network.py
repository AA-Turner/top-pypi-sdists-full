from enum import StrEnum


class PlanAdsLaunchBriefBodyNetworksItemType1Network(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
