from enum import StrEnum


class GetAdsAnalyticsBreakdownBy(StrEnum):
    CAMPAIGN = "campaign"
    CLIENT = "client"
    CONNECTION = "connection"
    COUNTRY = "country"
    DEVICE = "device"
    NETWORK = "network"
    OFFERING = "offering"

    def __str__(self) -> str:
        return str(self.value)
