from enum import StrEnum


class EmailMarketingImportBasis(StrEnum):
    CONSENT = "consent"
    SOFT_OPT_IN = "soft_opt_in"

    def __str__(self) -> str:
        return str(self.value)
