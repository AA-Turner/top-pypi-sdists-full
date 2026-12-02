from enum import StrEnum


class AdsAccountConnectionMetaScopesItem(StrEnum):
    ADS_MANAGEMENT = "ads_management"
    BUSINESS_MANAGEMENT = "business_management"
    PAGES_READ_ENGAGEMENT = "pages_read_engagement"
    PAGES_SHOW_LIST = "pages_show_list"

    def __str__(self) -> str:
        return str(self.value)
