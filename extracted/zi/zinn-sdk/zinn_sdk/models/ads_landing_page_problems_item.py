from enum import StrEnum


class AdsLandingPageProblemsItem(StrEnum):
    LP_BROKEN = "lp_broken"
    LP_COMPETITOR = "lp_competitor"
    LP_CTA_FOLD = "lp_cta_fold"
    LP_CTA_WRONG = "lp_cta_wrong"
    LP_INTENT = "lp_intent"
    LP_LANGUAGE = "lp_language"
    LP_QS_BELOW = "lp_qs_below"
    LP_REDIRECT = "lp_redirect"
    LP_SLOW = "lp_slow"

    def __str__(self) -> str:
        return str(self.value)
