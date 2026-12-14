from enum import StrEnum


class SeoAutopilotSiteOfferReasonType2Type1(StrEnum):
    NOT_A_REAL_SITE = "not_a_real_site"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NOT_ON_SALE = "not_on_sale"
    ON_PLAN = "on_plan"
    TEST_ORG = "test_org"

    def __str__(self) -> str:
        return str(self.value)
