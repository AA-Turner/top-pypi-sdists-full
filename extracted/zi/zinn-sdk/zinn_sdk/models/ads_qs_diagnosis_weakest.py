from enum import StrEnum


class AdsQsDiagnosisWeakest(StrEnum):
    AD_RELEVANCE = "ad_relevance"
    EXPECTED_CTR = "expected_ctr"
    LANDING_PAGE = "landing_page"

    def __str__(self) -> str:
        return str(self.value)
