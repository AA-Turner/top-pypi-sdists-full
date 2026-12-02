from enum import StrEnum


class AdsShieldClickCostSource(StrEnum):
    AVG_CPC = "avg_cpc"
    CAMPAIGN_DAY = "campaign_day"
    KEYWORD_DAY = "keyword_day"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
