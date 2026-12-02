from enum import StrEnum


class PlanAdsLaunchBriefBodyNetworksItemType0(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
