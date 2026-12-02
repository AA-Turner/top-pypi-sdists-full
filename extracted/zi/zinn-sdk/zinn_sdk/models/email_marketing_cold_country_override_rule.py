from enum import StrEnum


class EmailMarketingColdCountryOverrideRule(StrEnum):
    ALLOWED = "allowed"
    B2B_ONLY = "b2b_only"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
