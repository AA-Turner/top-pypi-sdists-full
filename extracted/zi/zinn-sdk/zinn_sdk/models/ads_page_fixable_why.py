from enum import StrEnum


class AdsPageFixableWhy(StrEnum):
    LP_COMPETITOR = "lp_competitor"
    LP_CTA_WRONG = "lp_cta_wrong"
    LP_INTENT = "lp_intent"

    def __str__(self) -> str:
        return str(self.value)
