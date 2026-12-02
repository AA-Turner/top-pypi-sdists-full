from enum import StrEnum


class ZinnCampaignsSesHoldReason(StrEnum):
    ZINNSESMANAGEDBOUNCERATEHIGH = "ZinnSesManagedBounceRateHigh"
    ZINNSESMANAGEDCOMPLAINTRATEHIGH = "ZinnSesManagedComplaintRateHigh"

    def __str__(self) -> str:
        return str(self.value)
