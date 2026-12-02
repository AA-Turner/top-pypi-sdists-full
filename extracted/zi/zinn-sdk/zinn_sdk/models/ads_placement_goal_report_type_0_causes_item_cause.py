from enum import StrEnum


class AdsPlacementGoalReportType0CausesItemCause(StrEnum):
    AD_RELEVANCE = "ad_relevance"
    BID = "bid"
    BUDGET = "budget"
    EXPECTED_CTR = "expected_ctr"
    LANDING_PAGE = "landing_page"
    MISSING_KEYWORDS = "missing_keywords"

    def __str__(self) -> str:
        return str(self.value)
