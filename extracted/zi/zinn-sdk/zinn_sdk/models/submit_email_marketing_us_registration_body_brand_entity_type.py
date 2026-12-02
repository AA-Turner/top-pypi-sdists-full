from enum import StrEnum


class SubmitEmailMarketingUsRegistrationBodyBrandEntityType(StrEnum):
    GOVERNMENT = "GOVERNMENT"
    NON_PROFIT = "NON_PROFIT"
    PRIVATE_PROFIT = "PRIVATE_PROFIT"
    PUBLIC_PROFIT = "PUBLIC_PROFIT"

    def __str__(self) -> str:
        return str(self.value)
