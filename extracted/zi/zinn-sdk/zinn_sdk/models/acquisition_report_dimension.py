from enum import StrEnum


class AcquisitionReportDimension(StrEnum):
    ADS_CAMPAIGN = "ads_campaign"
    ADS_KEYWORD = "ads_keyword"
    CAMPAIGN = "campaign"
    CHANNEL = "channel"
    COUNTRY = "country"
    LANDING_PAGE = "landing_page"
    MEDIUM = "medium"
    SOURCE = "source"

    def __str__(self) -> str:
        return str(self.value)
