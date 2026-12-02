from enum import StrEnum


class ListAdsCampaignObjectivesResponse200KindsItem(StrEnum):
    BRAND_DEFENCE = "brand_defence"
    LEADS = "leads"
    PROFIT = "profit"
    REACH = "reach"
    REVENUE = "revenue"
    TOP_OF_PAGE = "top_of_page"
    TRAFFIC = "traffic"

    def __str__(self) -> str:
        return str(self.value)
