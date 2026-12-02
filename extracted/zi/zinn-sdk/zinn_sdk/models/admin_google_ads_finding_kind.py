from enum import StrEnum


class AdminGoogleAdsFindingKind(StrEnum):
    AD_COPY = "ad_copy"
    BUDGET_SHIFT = "budget_shift"
    COUNTRY = "country"
    CREDIT = "credit"
    GOOD_TERM = "good_term"
    NEW_KEYWORD = "new_keyword"
    NEW_MARKET = "new_market"
    PACING = "pacing"
    POLICY = "policy"
    POOR_KEYWORD = "poor_keyword"
    REMARKETING = "remarketing"
    SELF_CHECK = "self_check"
    TRACKING = "tracking"
    WASTE_TERM = "waste_term"

    def __str__(self) -> str:
        return str(self.value)
