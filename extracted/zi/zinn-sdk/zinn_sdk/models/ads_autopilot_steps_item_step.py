from enum import StrEnum


class AdsAutopilotStepsItemStep(StrEnum):
    ASSETS = "assets"
    BIDS = "bids"
    BUDGETS = "budgets"
    COMPARE_PAGE = "compare_page"
    COUNTRY_CAMPAIGNS = "country_campaigns"
    GOALS = "goals"
    KEYWORDS = "keywords"
    NEGATIVES = "negatives"
    PAUSES = "pauses"
    REACH = "reach"

    def __str__(self) -> str:
        return str(self.value)
