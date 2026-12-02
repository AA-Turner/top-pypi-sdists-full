from enum import StrEnum


class AdsObjectiveTargetsObjective(StrEnum):
    BRAND_DEFENCE = "brand_defence"
    LEADS = "leads"
    NONE = "none"
    PROFIT = "profit"
    REACH = "reach"
    REVENUE = "revenue"
    TOP_OF_PAGE = "top_of_page"
    TRAFFIC = "traffic"

    def __str__(self) -> str:
        return str(self.value)
