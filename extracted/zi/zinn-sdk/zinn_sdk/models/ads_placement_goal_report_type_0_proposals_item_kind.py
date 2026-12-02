from enum import StrEnum


class AdsPlacementGoalReportType0ProposalsItemKind(StrEnum):
    BUDGET = "budget"
    CAP = "cap"
    CONCENTRATE = "concentrate"
    FIX_PAGE = "fix_page"
    KEEP_OBJECTIVE = "keep_objective"
    LIFT_CTR = "lift_ctr"
    REWRITE_ADS = "rewrite_ads"
    TIS = "tis"

    def __str__(self) -> str:
        return str(self.value)
