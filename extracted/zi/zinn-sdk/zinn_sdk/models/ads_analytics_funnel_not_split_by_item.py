from enum import StrEnum


class AdsAnalyticsFunnelNotSplitByItem(StrEnum):
    CAMPAIGN = "campaign"
    COUNTRY = "country"
    DEVICE = "device"
    OFFERING = "offering"

    def __str__(self) -> str:
        return str(self.value)
