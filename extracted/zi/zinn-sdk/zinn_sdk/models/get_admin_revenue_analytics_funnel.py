from enum import StrEnum


class GetAdminRevenueAnalyticsFunnel(StrEnum):
    ADS_CAMPAIGN = "ads_campaign"
    CHANNEL = "channel"
    COUNTRY = "country"

    def __str__(self) -> str:
        return str(self.value)
